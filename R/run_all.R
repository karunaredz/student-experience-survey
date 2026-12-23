# Weighting, estimation, measurement checks and the Monte Carlo study.
# Run from the repository root:  Rscript R/run_all.R
# Results go to reports/tables/ (CSV) and reports/results.json.

source("R/montecarlo.R")
suppressPackageStartupMessages({
  library(psych)
  library(lavaan)
  library(parallel)
})

out_dir <- "reports/tables"
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)
save <- function(df, name) write.csv(df, file.path(out_dir, paste0(name, ".csv")), row.names = FALSE)

inp <- read_inputs("data")
pop <- read.csv("data/population_truth.csv", stringsAsFactors = FALSE)
sim <- fromJSON("data/simulation.json")
truth <- population_truth(pop)
d <- build_designs(inp$sample, inp$totals)
s <- d$sample
resp <- s[s$responded, ]

# ---------------------------------------------------------------------------
# 1. Response and weights
# ---------------------------------------------------------------------------
message("weights")
rates <- do.call(rbind, lapply(c("stratum", "residency", "load", "age_group", "first_year"),
  function(v) {
    r <- aggregate(s$responded, list(level = as.character(s[[v]])), mean)
    n <- aggregate(s$responded, list(level = as.character(s[[v]])), length)
    data.frame(variable = v, level = r$level, invited = n$x, response_rate = r$x)
  }))
save(rates, "response_rates")

wdiag <- rbind(
  design = weight_diagnostics(resp$d),
  nonresponse = weight_diagnostics(resp$w_nr),
  raked = weight_diagnostics(weights(d$raked))
)
wdiag <- data.frame(weights = rownames(wdiag), wdiag, row.names = NULL)
save(wdiag, "weight_diagnostics")

# Margins before and after raking, against the frame.
margins <- do.call(rbind, lapply(c("residency", "load", "age_group"), function(v) {
  pop_t <- unlist(inp$totals[[v]])
  f <- as.formula(paste0("~", v))
  before <- svytotal(f, d$nonresponse)
  after <- svytotal(f, d$raked)
  unw <- table(resp[[v]]) / nrow(resp) * inp$totals$N
  data.frame(variable = v, level = names(pop_t), population = as.numeric(pop_t),
             unweighted = as.numeric(unw[names(pop_t)]),
             nonresponse = as.numeric(coef(before)), raked = as.numeric(coef(after)))
}))
save(margins, "margins")

# ---------------------------------------------------------------------------
# 2. Estimates against the truth, for one survey
# ---------------------------------------------------------------------------
message("estimates")
est <- do.call(rbind, lapply(c("unweighted", "design", "nonresponse", "raked"), function(nm) {
  r <- do.call(rbind, lapply(names(truth), function(v) estimate(d[[nm]], v)))
  r$estimator <- nm
  r
}))
est$deff[est$estimator == "unweighted"] <- NA
est$truth <- truth[est$outcome]
est$error <- est$estimate - est$truth
est$covered <- est$lower <= est$truth & est$truth <= est$upper
save(est, "estimates_vs_truth")

items <- c(unlist(ITEMS), "overall")
item_est <- do.call(rbind, lapply(items, function(i) {
  des <- d$raked
  des$variables$agree <- as.numeric(des$variables[[i]] >= 4)
  r <- estimate(des, "agree")
  r$outcome <- i
  r
}))
item_truth <- sapply(items, function(i) mean(pop[[i]] >= 4))
item_est$truth <- item_truth[item_est$outcome]
save(item_est, "item_agreement")

domains <- do.call(rbind, lapply(c("residency", "load", "level", "faculty", "first_year"),
  function(g) do.call(rbind, lapply(c("overall_agree", CONSTRUCTS),
    function(v) estimate_by(d$raked, v, g)))))
dom_truth <- do.call(rbind, lapply(c("residency", "load", "level", "faculty", "first_year"),
  function(g) do.call(rbind, lapply(c("overall_agree", CONSTRUCTS), function(v) {
    y <- if (v == "overall_agree") as.numeric(pop$overall >= 4) else pop[[paste0("score_", v)]]
    a <- aggregate(y, list(level = as.character(pop[[g]])), mean)
    data.frame(outcome = v, group = g, level = a$level, truth = a$x)
  }))))
domains <- merge(domains, dom_truth, by = c("outcome", "group", "level"))
save(domains, "domain_estimates")

# ---------------------------------------------------------------------------
# 3. Comment topics, if the text analysis has run
# ---------------------------------------------------------------------------
topics_file <- "data/comment_topics.csv"
topic_est <- NULL
if (file.exists(topics_file)) {
  message("topics")
  tp <- read.csv(topics_file, stringsAsFactors = FALSE)
  topic_cols <- grep("^topic_", names(tp), value = TRUE)
  des <- d$raked
  des$variables <- merge(des$variables, tp, by = "student_id", all.x = TRUE, sort = FALSE)
  # merge() reorders rows; restore the design's order before using it.
  des$variables <- des$variables[match(d$raked$variables$student_id,
                                       des$variables$student_id), ]
  des$variables$commented <- !is.na(des$variables[[topic_cols[1]]])
  com <- subset(des, commented)
  topic_est <- do.call(rbind, lapply(topic_cols, function(tc) {
    overall <- estimate(com, tc)
    overall$group <- "all"
    overall$level <- "all"
    by_res <- estimate_by(com, tc, "residency")
    by_load <- estimate_by(com, tc, "load")
    rbind(overall[, names(by_res)], by_res, by_load)
  }))
  unw <- sapply(topic_cols, function(tc) mean(tp[[tc]]))
  topic_est$unweighted_all <- unw[topic_est$outcome]
  save(topic_est, "topic_prevalence")
  topic_sent <- estimate(com, "sentiment")
  sent_by <- estimate_by(com, "sentiment", "residency")
}

# ---------------------------------------------------------------------------
# 4. Measurement: reliability and confirmatory factor analysis
# ---------------------------------------------------------------------------
message("measurement")
X <- resp[, unlist(ITEMS)]
rel <- do.call(rbind, lapply(CONSTRUCTS, function(cn) {
  cols <- ITEMS[[cn]]
  keys <- ifelse(cols %in% REVERSED, -1, 1)
  a <- suppressWarnings(psych::alpha(X[, cols], keys = keys, warnings = FALSE))
  data.frame(construct = cn, alpha = a$total$raw_alpha,
             alpha_lower = as.numeric(unlist(a$feldt$lower.ci)[1]),
             alpha_upper = as.numeric(unlist(a$feldt$upper.ci)[1]))
}))

model <- paste(sapply(CONSTRUCTS, function(cn) paste(cn, "=~", paste(ITEMS[[cn]], collapse = " + "))),
               collapse = "\n")
Xo <- X
fit <- cfa(model, data = Xo, ordered = unlist(ITEMS), estimator = "WLSMV", std.lv = TRUE)
fm <- fitMeasures(fit, c("chisq.scaled", "df", "pvalue.scaled", "cfi.scaled", "tli.scaled",
                         "rmsea.scaled", "rmsea.ci.lower.scaled", "rmsea.ci.upper.scaled", "srmr"))
std <- standardizedSolution(fit)
load <- std[std$op == "=~", c("lhs", "rhs", "est.std", "ci.lower", "ci.upper")]
names(load) <- c("construct", "item", "loading", "lower", "upper")
true_load <- c(teaching = c(0.82, 0.76, 0.68, 0.72), support = c(0.78, 0.70, 0.66, 0.60),
               belonging = c(0.80, 0.70, 0.78, 0.86), workload = c(0.80, 0.66, 0.72, 0.78))
load$true <- as.numeric(true_load)
load$true[load$item %in% REVERSED] <- -load$true[load$item %in% REVERSED]
save(load, "cfa_loadings")

rel$omega <- sapply(CONSTRUCTS, function(cn) {
  l <- abs(load$loading[load$construct == cn])
  sum(l)^2 / (sum(l)^2 + sum(1 - l^2))
})
save(rel, "reliability")

fcor <- std[std$op == "~~" & std$lhs != std$rhs & std$lhs %in% CONSTRUCTS,
            c("lhs", "rhs", "est.std", "ci.lower", "ci.upper")]
save(fcor, "factor_correlations")

# Measurement invariance across residency: configural, equal loadings, equal loadings
# and thresholds. Small drops in CFI (under 0.01) support comparing groups.
Xg <- cbind(X, residency = resp$residency)
inv <- lapply(list(configural = "", loadings = "loadings",
                   thresholds = c("loadings", "thresholds")), function(eq) {
  f <- if (identical(eq, "")) {
    cfa(model, data = Xg, ordered = unlist(ITEMS), estimator = "WLSMV", std.lv = TRUE,
        group = "residency")
  } else {
    cfa(model, data = Xg, ordered = unlist(ITEMS), estimator = "WLSMV", std.lv = TRUE,
        group = "residency", group.equal = eq)
  }
  fitMeasures(f, c("cfi.scaled", "rmsea.scaled", "srmr"))
})
inv <- data.frame(model = names(inv), do.call(rbind, inv), row.names = NULL)
inv$delta_cfi <- c(NA, diff(inv$cfi.scaled))
save(inv, "invariance")

# ---------------------------------------------------------------------------
# 5. Monte Carlo study
# ---------------------------------------------------------------------------
reps <- as.integer(Sys.getenv("SES_REPS", "300"))
cores <- max(1, detectCores() - 0)
message(sprintf("monte carlo: %d replicates per scenario on %d cores", reps, cores))
truth_mc <- population_truth(pop)
scen <- list(MAR = mar_propensity(pop, sim$response_on_belonging), MNAR = pop$p_respond)
RNGkind("L'Ecuyer-CMRG")
mc <- do.call(rbind, lapply(names(scen), function(sc) {
  set.seed(20261223)
  x <- mclapply(seq_len(reps), function(r) {
    y <- one_replicate(pop, scen[[sc]], inp$totals, truth_mc)
    y$rep <- r
    y
  }, mc.cores = cores, mc.set.seed = TRUE)
  x <- do.call(rbind, x)
  x$scenario <- sc
  x
}))
mc$truth <- truth_mc[mc$outcome]
mcs <- summarise_montecarlo(mc)
save(mcs, "montecarlo")

# ---------------------------------------------------------------------------
# Summary for the report
# ---------------------------------------------------------------------------
results <- list(
  simulation = sim,
  invited = nrow(s),
  respondents = nrow(resp),
  response_rate = mean(s$responded),
  cfa_fit = as.list(fm),
  mc_reps = reps,
  propensity_classes = length(unique(s$nr_class)),
  r_version = R.version.string,
  packages = list(survey = as.character(packageVersion("survey")),
                  lavaan = as.character(packageVersion("lavaan")),
                  psych = as.character(packageVersion("psych")))
)
if (!is.null(topic_est)) {
  results$sentiment <- as.list(topic_sent)
  results$sentiment_by_residency <- sent_by
}
write_json_pretty(results, "reports/results.json")
message("done")
