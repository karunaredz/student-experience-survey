# student-experience-survey

Design-based analysis of a student experience survey: stratified sampling, non-response
adjustment and raking in R, measurement checks, and topic and sentiment analysis of open
comments in Python. The survey is simulated from a written-down model of "The
University", so every estimate can be checked against the true population value, and
the whole survey can be repeated to test whether the weights really work.

[![CI](https://github.com/karunaredz/student-experience-survey/actions/workflows/ci.yml/badge.svg)](https://github.com/karunaredz/student-experience-survey/actions/workflows/ci.yml)

## Why simulated data

A real survey can never tell you how wrong it is: the population values are unknown.
Here they are known. That turns the usual questions into ones with answers. Do the
weights remove the bias? Do the 95% intervals contain the truth 95% of the time? What
happens when people's decision to respond depends on the very thing being measured?

The data-generating model is documented in full in [docs/simulation.md](docs/simulation.md).
All data are regenerated from a fixed seed; none is committed.

## The survey

- **Population:** 32,000 students in 12 strata (six faculties by undergraduate or
  postgraduate), with residency, study load, age group and first-year status.
- **Questionnaire:** 16 Likert items measuring teaching, support, belonging and
  workload (one negatively worded), plus overall satisfaction and an open comment.
- **Sample:** 800 invited per stratum (9,600 in all), oversampling small strata.
- **Response:** 31%, lower among international, part-time and first-year students, and
  rising with a student's sense of belonging.

## Findings

**1. Under "missing at random", the weights work.** In 300 repeated surveys where
response depends only on characteristics the University records, design weights plus
a non-response adjustment plus raking leave no detectable bias for any outcome, and
95% intervals cover the truth 94% to 97% of the time.
([Monte Carlo study](reports/montecarlo.md))

**2. When response depends on the outcome itself, weighting cannot finish the job.** If
students who feel they belong are more likely to respond, the raked estimate of
belonging stays 0.08 points too high on the 1 to 5 scale, and its 95% interval covers
the truth in only 1% of surveys. The standard errors are right; the estimate is biased.
No variable in the frame carries the missing information.

![Bias by estimator](reports/figures/montecarlo_bias.png)

**3. Design weights alone can make estimates worse.** They correct for oversampling but
not for who responds, and in this survey those two errors partly cancel in the
unweighted mean.

**4. Gaps between groups are not automatically protected.** In the simulated survey, the
full-time versus part-time gap in belonging is estimated at 0.28 against a true 0.36.
([weighting report](reports/weighting.md))

**5. The questionnaire measures what it should.** Omega is 0.79 to 0.87 for the four
constructs, the factor model recovers the true loadings, and measurement is invariant
across residency. With simulated data this checks the code, not the instrument; with
real data the same checks become the evidence. ([measurement](reports/measurement.md))

**6. The survey's own ratings beat a sentiment lexicon.** A model trained on comments
to predict each student's satisfaction rating scores the true tone of comments with an
AUC of 0.89, against 0.68 for the VADER lexicon, which misses complaints written without
negative words. Topic modelling finds eight topics with 82% purity.
([comments](reports/comments.md))

## What a real survey should take from this

- Report the design effect and effective sample size with every weighted estimate.
  Here weighting costs about 1,160 of 2,966 respondents in effective sample size.
- Present weighting as a correction for the variables you have, not for those you
  do not.
- Look for non-ignorable non-response: compare early and late respondents, follow up
  a sample of non-respondents, or link responses to administrative outcomes known for
  everyone.
- Check measurement invariance before comparing groups.
- Use the structured answers to supervise analysis of the comments.

## Method

| Step | Choice |
| :--- | :--- |
| Design weights | N_h / n_h for the stratified sample |
| Non-response | Design-weighted logistic propensity model, five weighting classes (Little, 1986) |
| Calibration | Raking to stratum, residency, load and age totals, bounded (Deville and Särndal, 1992) |
| Estimation | survey package, Taylor linearisation, finite population correction (Lumley, 2004) |
| Reliability | Cronbach's alpha with Feldt intervals, ordinal omega |
| Structure | Ordinal CFA by WLSMV in lavaan, invariance across residency |
| Topics | Stemmed TF-IDF, NMF, number of topics by resampling stability |
| Sentiment | VADER versus a cross-fitted model trained on the survey's own ratings |
| Evaluation | Monte Carlo study with MAR and MNAR response, 300 replicates each (Morris et al., 2019) |

Details and references: [docs/method.md](docs/method.md).

## Reproduce

Requires [uv](https://docs.astral.sh/uv/), Python 3.12 or 3.13, and R 4.3 or later.

```bash
git clone https://github.com/karunaredz/student-experience-survey.git
cd student-experience-survey
uv sync
Rscript R/packages.R      # survey, psych, lavaan, jsonlite, testthat
uv run ses all
```

`ses all` runs four steps, which can also be run alone:

| Command | What it does | Language | Time |
| :--- | :--- | :--- | ---: |
| `ses simulate` | Population, sample, responses and comments | Python | seconds |
| `ses text` | Topics and sentiment of the comments | Python | seconds |
| `ses weights` | Weights, estimates, measurement, Monte Carlo study | R | 2 to 3 minutes |
| `ses report` | Markdown reports and figures | Python | seconds |

`ses weights --reps 50` gives a quicker, rougher Monte Carlo study. Results are
deterministic for a given seed and number of replicates.

Tests:

```bash
uv run pytest
uv run ruff check .
Rscript -e 'testthat::test_dir("tests/testthat")'
```

## Repository layout

```
src/sesurvey/
  simulate.py    population, questionnaire, sample, response
  comments.py    open comments with known topic and tone
  text.py        stemming, NMF topics, stability, sentiment
  report.py      markdown reports
  plots.py       figures
R/
  functions.R    design weights, non-response adjustment, raking, estimation
  montecarlo.R   repeated surveys under MAR and MNAR
  run_all.R      the full analysis, writing reports/tables/
reports/         weighting, Monte Carlo, measurement and comments reports
docs/            simulation model and method, with references
tests/           pytest and testthat
```

## Limitations

- The data are simulated. Real non-response, real questionnaires and real comments are
  messier, and the size of the MNAR effect here is an assumption, not an estimate.
- The factor model fits perfectly because the data came from it.
- Simulated comments have no spelling errors, sarcasm or other languages.
- The variance estimates treat the non-response classes as fixed; the Monte Carlo study
  shows this has little effect here.

## Licence

MIT (see [LICENSE](LICENSE)).
