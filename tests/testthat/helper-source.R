# Load the analysis functions from the repository root.
local({
  root <- normalizePath(file.path(getwd(), "..", ".."))
  old <- setwd(root)
  on.exit(setwd(old))
  source("R/functions.R")
  source("R/montecarlo.R")
})

# A small population and survey with the same columns as the simulated data.
make_population <- function(n = 4000, seed = 1) {
  set.seed(seed)
  pop <- data.frame(
    student_id = seq_len(n),
    faculty = sample(c("Arts", "Science"), n, replace = TRUE),
    level = sample(c("UG", "PG"), n, replace = TRUE, prob = c(0.75, 0.25)),
    residency = sample(c("Domestic", "International"), n, replace = TRUE, prob = c(0.8, 0.2)),
    load = sample(c("Full-time", "Part-time"), n, replace = TRUE, prob = c(0.75, 0.25)),
    age_group = sample(c("Under 20", "20-24", "25-34", "35+"), n, replace = TRUE),
    first_year = runif(n) < 0.3,
    stringsAsFactors = FALSE
  )
  pop$stratum <- paste(pop$faculty, pop$level)
  pop$lat_belonging <- rnorm(n) - 0.4 * (pop$load == "Part-time")
  for (i in unlist(ITEMS)) {
    pop[[i]] <- pmin(5, pmax(1, round(3.4 + 0.8 * pop$lat_belonging + rnorm(n, 0, 0.8))))
  }
  pop$overall <- pmin(5, pmax(1, round(3.5 + 0.7 * pop$lat_belonging + rnorm(n, 0, 0.8))))
  pop$p_respond <- plogis(-0.8 - 0.7 * (pop$residency == "International") +
                            0.2 * pop$lat_belonging)
  for (cn in CONSTRUCTS) {
    m <- sapply(ITEMS[[cn]], function(i) if (i %in% REVERSED) 6 - pop[[i]] else pop[[i]])
    pop[[paste0("score_", cn)]] <- rowMeans(m)
  }
  pop
}

make_totals <- function(pop) {
  list(
    N = nrow(pop),
    stratum = as.list(table(pop$stratum)),
    residency = as.list(table(pop$residency)),
    load = as.list(table(pop$load)),
    age_group = as.list(table(pop$age_group))
  )
}
