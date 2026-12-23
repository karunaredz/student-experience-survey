pop <- make_population()
totals <- make_totals(pop)
set.seed(2)
s <- draw_survey(pop, pop$p_respond, per_stratum = 400)

test_that("design weights add up to the population", {
  w <- design_weights(s, totals)
  expect_equal(sum(w$d), nrow(pop))
  by_stratum <- tapply(w$d, w$stratum, sum)
  expect_equal(as.numeric(by_stratum[names(totals$stratum)]),
               as.numeric(unlist(totals$stratum)))
})

test_that("non-response adjustment keeps the weighted total", {
  w <- nonresponse_adjust(design_weights(s, totals))
  expect_equal(sum(w$w_nr), sum(w$d), tolerance = 1e-8)
  expect_true(all(w$w_nr[!w$responded] == 0))
  expect_true(all(w$w_nr[w$responded] >= w$d[w$responded]))
})

test_that("raked weights reproduce every population margin", {
  d <- build_designs(s, totals)
  for (v in c("stratum", "residency", "load", "age_group")) {
    got <- coef(svytotal(as.formula(paste0("~", v)), d$raked))
    names(got) <- sub(v, "", names(got))
    want <- unlist(totals[[v]])
    expect_equal(as.numeric(got[names(want)]), as.numeric(want), tolerance = 1e-4)
  }
})

test_that("the negatively worded item is reversed in construct scores", {
  x <- data.frame(T1 = 5, T2 = 5, T3 = 5, T4 = 5, S1 = 1, S2 = 1, S3 = 1, S4 = 1,
                  B1 = 3, B2 = 3, B3 = 3, B4 = 3, W1 = 5, W2 = 5, W3 = 1, W4 = 5, overall = 4)
  y <- add_scores(x)
  expect_equal(y$workload, 5)
  expect_equal(y$teaching, 5)
  expect_equal(y$overall_agree, 1)
})

test_that("Kish design effect is 1 for equal weights and grows with spread", {
  expect_equal(unname(weight_diagnostics(rep(3, 50))["kish_deff"]), 1)
  expect_gt(unname(weight_diagnostics(c(rep(1, 50), rep(10, 50)))["kish_deff"]), 1.5)
})

test_that("the MAR scenario keeps the average response rate", {
  p <- mar_propensity(pop, 0.2)
  expect_equal(mean(p), mean(pop$p_respond), tolerance = 1e-6)
  expect_lt(abs(cor(qlogis(p), pop$lat_belonging)), abs(cor(qlogis(pop$p_respond),
                                                              pop$lat_belonging)))
})

test_that("Monte Carlo summary measures bias against the truth", {
  set.seed(3)
  res <- run_montecarlo(pop, totals, reps = 3, coef = 0.2)
  sm <- summarise_montecarlo(res)
  expect_setequal(unique(sm$estimator), c("unweighted", "design", "nonresponse", "raked"))
  expect_true(all(sm$coverage >= 0 & sm$coverage <= 1))
  one <- res[res$scenario == "MAR" & res$estimator == "raked" & res$outcome == "belonging", ]
  expect_equal(sm$bias[sm$scenario == "MAR" & sm$estimator == "raked" &
                         sm$outcome == "belonging"], mean(one$estimate - one$truth))
})
