# Monte Carlo evaluation of the weighting steps.
#
# The population is fixed and fully known. Each replicate draws a new stratified sample
# and a new set of responses, applies every weighting step, and records each
# estimator's error and whether its 95% confidence interval covers the true value.
# Over many replicates this gives each estimator's bias, standard error, root mean
# squared error and interval coverage.
#
# Two response scenarios are compared:
#   MAR      response depends only on characteristics in the frame, so weighting on
#            them can in principle remove the bias;
#   MNAR     response also depends on belonging itself, which no frame variable
#            captures (as in the simulated survey).

if (!exists("build_designs")) source("R/functions.R")

OUTCOMES <- c("overall_agree", "teaching", "support", "belonging", "workload")

population_truth <- function(pop) {
  c(
    overall_agree = mean(pop$overall >= 4),
    teaching = mean(pop$score_teaching),
    support = mean(pop$score_support),
    belonging = mean(pop$score_belonging),
    workload = mean(pop$score_workload)
  )
}

# Response probabilities with the dependence on belonging removed, and the intercept
# moved so the average response rate is unchanged.
mar_propensity <- function(pop, coef) {
  eta <- qlogis(pop$p_respond) - coef * pop$lat_belonging
  target <- mean(pop$p_respond)
  shift <- uniroot(function(a) mean(plogis(eta + a)) - target, c(-5, 5), tol = 1e-12)$root
  plogis(eta + shift)
}

draw_survey <- function(pop, p, per_stratum = 800) {
  idx <- unlist(lapply(split(seq_len(nrow(pop)), pop$stratum), function(i) {
    if (length(i) <= per_stratum) i else sample(i, per_stratum)
  }))
  s <- pop[idx, c("student_id", "stratum", AUX, "overall", unlist(ITEMS))]
  s$first_year <- as.logical(s$first_year)
  s$responded <- runif(length(idx)) < p[idx]
  items <- c("overall", unlist(ITEMS))
  s[!s$responded, items] <- NA
  s
}

one_replicate <- function(pop, p, totals, truth) {
  s <- draw_survey(pop, p)
  d <- build_designs(s, totals)
  out <- list()
  for (nm in c("unweighted", "design", "nonresponse", "raked")) {
    for (v in names(truth)) {
      m <- svymean(as.formula(paste0("~", v)), d[[nm]], na.rm = TRUE)
      est <- as.numeric(coef(m))
      se <- as.numeric(SE(m))
      out[[length(out) + 1]] <- data.frame(
        estimator = nm, outcome = v, estimate = est, se = se,
        covered = abs(est - truth[[v]]) <= qnorm(0.975) * se
      )
    }
  }
  do.call(rbind, out)
}

run_montecarlo <- function(pop, totals, reps = 300, coef = 0.15, seed = 1) {
  truth <- population_truth(pop)
  scenarios <- list(MAR = mar_propensity(pop, coef), MNAR = pop$p_respond)
  res <- list()
  for (sc in names(scenarios)) {
    set.seed(seed)
    for (r in seq_len(reps)) {
      x <- one_replicate(pop, scenarios[[sc]], totals, truth)
      x$scenario <- sc
      x$rep <- r
      res[[length(res) + 1]] <- x
    }
  }
  res <- do.call(rbind, res)
  res$truth <- truth[res$outcome]
  res
}

summarise_montecarlo <- function(res) {
  keys <- unique(res[, c("scenario", "estimator", "outcome")])
  rows <- lapply(seq_len(nrow(keys)), function(i) {
    k <- keys[i, ]
    x <- res[res$scenario == k$scenario & res$estimator == k$estimator &
               res$outcome == k$outcome, ]
    err <- x$estimate - x$truth
    data.frame(
      k,
      reps = nrow(x),
      truth = x$truth[1],
      bias = mean(err),
      bias_mcse = sd(err) / sqrt(nrow(x)),
      empirical_se = sd(x$estimate),
      mean_se = mean(x$se),
      rmse = sqrt(mean(err^2)),
      coverage = mean(x$covered),
      row.names = NULL
    )
  })
  do.call(rbind, rows)
}
