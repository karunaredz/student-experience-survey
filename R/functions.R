# Survey weighting and estimation for the student experience survey.
#
# Weights are built in three steps, each removing a different source of imbalance:
#   1. Design weights undo the unequal selection probabilities of the stratified sample.
#   2. A non-response adjustment within response-propensity classes undoes differential
#      response on known characteristics (Little, 1986).
#   3. Raking to population totals makes the weighted respondents match the frame on
#      stratum, residency, study load and age group (Deville and Sarndal, 1992). Bounds
#      on the raking adjustment keep extreme weights in check.
#
# All variance estimates use Taylor linearisation with the stratified design
# (Lumley, 2004).

suppressPackageStartupMessages({
  library(survey)
  library(jsonlite)
})

options(survey.lonely.psu = "adjust")

AUX <- c("faculty", "level", "residency", "load", "age_group", "first_year")
CONSTRUCTS <- c("teaching", "support", "belonging", "workload")
ITEMS <- list(
  teaching = c("T1", "T2", "T3", "T4"),
  support = c("S1", "S2", "S3", "S4"),
  belonging = c("B1", "B2", "B3", "B4"),
  workload = c("W1", "W2", "W3", "W4")
)
REVERSED <- "W3"

read_inputs <- function(data_dir = "data") {
  sample <- read.csv(file.path(data_dir, "sample.csv"), stringsAsFactors = FALSE)
  totals <- fromJSON(file.path(data_dir, "totals.json"))
  sample$first_year <- as.logical(sample$first_year)
  sample$responded <- as.logical(sample$responded)
  list(sample = sample, totals = totals)
}

# Construct scores: mean of four items on the 1 to 5 scale, with W3 flipped.
add_scores <- function(df) {
  for (c in CONSTRUCTS) {
    cols <- ITEMS[[c]]
    # cbind keeps a matrix even for a single row, where sapply would return a vector.
    m <- do.call(cbind, lapply(cols, function(i) if (i %in% REVERSED) 6 - df[[i]] else df[[i]]))
    df[[c]] <- rowMeans(m)
  }
  df$overall_agree <- as.numeric(df$overall >= 4)
  df
}

# Step 1: design weights N_h / n_h for the invited sample.
design_weights <- function(sample, totals) {
  N_h <- unlist(totals$stratum)
  n_h <- table(sample$stratum)
  sample$N_h <- as.numeric(N_h[sample$stratum])
  sample$d <- as.numeric(N_h[sample$stratum] / n_h[sample$stratum])
  sample
}

# Step 2: non-response adjustment within classes of estimated response propensity.
#
# The propensity is modelled on the auxiliaries by design-weighted logistic regression
# on the whole invited sample. Invitees are grouped into classes by propensity, and
# within each class respondents' weights are scaled up by the inverse of the weighted
# response rate. Classes are more stable than inverse propensities, which can explode
# for the rare students the model predicts will almost never respond.
nonresponse_adjust <- function(sample, n_classes = 5) {
  f <- as.formula(paste("responded ~", paste(AUX, collapse = " + ")))
  des <- svydesign(ids = ~1, strata = ~stratum, fpc = ~N_h, weights = ~d, data = sample)
  fit <- suppressWarnings(svyglm(f, design = des, family = quasibinomial()))
  sample$propensity <- as.numeric(predict(fit, type = "response"))
  cuts <- unique(quantile(sample$propensity, probs = seq(0, 1, length.out = n_classes + 1)))
  sample$nr_class <- cut(sample$propensity, cuts, include.lowest = TRUE, labels = FALSE)
  rate <- tapply(sample$d * sample$responded, sample$nr_class, sum) /
    tapply(sample$d, sample$nr_class, sum)
  sample$nr_rate <- as.numeric(rate[sample$nr_class])
  sample$w_nr <- ifelse(sample$responded, sample$d / sample$nr_rate, 0)
  attr(sample, "propensity_model") <- fit
  sample
}

pop_totals <- function(totals, formula_vars = c("stratum", "residency", "load", "age_group")) {
  # Totals in the order survey::calibrate expects: intercept, then the non-reference
  # level of each factor (levels sorted, as in model.matrix).
  out <- c(`(Intercept)` = totals$N)
  for (v in formula_vars) {
    t <- unlist(totals[[v]])
    t <- t[sort(names(t))]
    out <- c(out, setNames(t[-1], paste0(v, names(t)[-1])))
  }
  out
}

respondent_design <- function(sample, weight = "w_nr") {
  resp <- sample[sample$responded, ]
  for (v in c("stratum", "residency", "load", "age_group")) {
    resp[[v]] <- factor(resp[[v]], levels = sort(unique(sample[[v]])))
  }
  svydesign(ids = ~1, strata = ~stratum, fpc = ~N_h, weights = as.formula(paste0("~", weight)),
            data = resp)
}

# Step 3: raking to population margins, with bounds on the adjustment factor.
rake_design <- function(des, totals, bounds = c(0.4, 2.5)) {
  calibrate(des, formula = ~ stratum + residency + load + age_group,
            population = pop_totals(totals), calfun = "raking", bounds = bounds,
            maxit = 200)
}

# All four designs used in the comparison, from the naive mean to the final weights.
build_designs <- function(sample, totals) {
  s <- design_weights(sample, totals)
  s <- nonresponse_adjust(s)
  s$one <- 1
  s <- add_scores(s)
  resp <- s[s$responded, ]
  list(
    sample = s,
    unweighted = svydesign(ids = ~1, weights = ~one, data = resp),
    design = respondent_design(s, "d"),
    nonresponse = respondent_design(s, "w_nr"),
    raked = rake_design(respondent_design(s, "w_nr"), totals)
  )
}

# Kish's approximate design effect from unequal weights, 1 + CV^2, and effective n.
weight_diagnostics <- function(w) {
  w <- w[w > 0]
  cv2 <- var(w) / mean(w)^2 * (length(w) - 1) / length(w)
  c(n = length(w), sum = sum(w), min = min(w), median = median(w), max = max(w),
    ratio_max_min = max(w) / min(w), kish_deff = 1 + cv2, n_effective = length(w) / (1 + cv2))
}

estimate <- function(des, var) {
  f <- as.formula(paste0("~", var))
  m <- svymean(f, des, na.rm = TRUE, deff = TRUE)
  ci <- confint(m)
  data.frame(
    outcome = var,
    estimate = as.numeric(coef(m)),
    se = as.numeric(SE(m)),
    lower = ci[1, 1],
    upper = ci[1, 2],
    deff = as.numeric(deff(m)),
    row.names = NULL
  )
}

estimate_by <- function(des, var, by) {
  r <- svyby(as.formula(paste0("~", var)), as.formula(paste0("~", by)), des, svymean,
             na.rm = TRUE, deff = TRUE, keep.var = TRUE)
  ci <- confint(r)
  data.frame(
    outcome = var,
    group = by,
    level = as.character(r[[by]]),
    estimate = as.numeric(coef(r)),
    se = as.numeric(SE(r)),
    lower = ci[, 1],
    upper = ci[, 2],
    deff = as.numeric(deff(r)),
    row.names = NULL
  )
}

write_json_pretty <- function(x, path) {
  writeLines(toJSON(x, auto_unbox = TRUE, pretty = TRUE, digits = NA), path)
}
