# Weighting and estimation

*All data in this repository are simulated. "The University" is a simulated institution; see [docs/simulation.md](../docs/simulation.md).*

## Design

The University has 32,000 students in 12 strata (six faculties by undergraduate or postgraduate). An equal number were invited from each stratum, 9,600 in all, so small strata are oversampled. 2,966 responded (30.9%).

Weights are built in three steps:

1. **Design weights**, N_h / n_h, undo the unequal chances of selection.
2. **Non-response adjustment**: a design-weighted logistic model of response on faculty, level, residency, load, age group and first-year status gives each invitee a response propensity. Invitees are grouped into 5 classes by propensity, and respondents' weights are divided by their class's weighted response rate (Little, 1986).
3. **Raking** to the population counts of stratum, residency, study load and age group, with the adjustment bounded between 0.4 and 2.5 (Deville and Sarndal, 1992).

![Response rates](figures/response_rates.png)

## Weights

| weights | n | sum | min | median | max | ratio_max_min | kish_deff | n_effective |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| design | 2,966 | 9,794 | 1.18 | 2.09 | 7.60 | 6.46 | 1.44 | 2,064 |
| nonresponse | 2,966 | 32,000 | 2.61 | 7.16 | 43.44 | 16.67 | 1.60 | 1,848 |
| raked | 2,966 | 32,000 | 2.47 | 7.23 | 50.18 | 20.34 | 1.64 | 1,808 |

The final weights have a Kish design effect of 1.64: unequal weighting costs the equivalent of 1,158 respondents, leaving an effective sample of 1,808. That is the price of removing bias, and it is built into every standard error below. (Design weights sum to less than the population because they apply to respondents only, before the non-response adjustment.)

## Margins before and after raking

| variable | level | population | unweighted | nonresponse | raked |
| :--- | :--- | ---: | ---: | ---: | ---: |
| residency | Domestic | 26,097 | 27,425 | 26,305 | 26,097 |
| residency | International | 5,903 | 4,575 | 5,695 | 5,903 |
| load | Full-time | 25,218 | 25,505 | 25,411 | 25,218 |
| load | Part-time | 6,782 | 6,495 | 6,589 | 6,782 |
| age_group | 20-24 | 13,152 | 12,753 | 13,764 | 13,152 |
| age_group | 25-34 | 6,003 | 8,955 | 5,960 | 6,003 |
| age_group | 35+ | 3,244 | 4,931 | 3,313 | 3,244 |
| age_group | Under 20 | 9,601 | 5,362 | 8,963 | 9,601 |

Unweighted, the respondents over-represent older students and under-represent international students and those under 20. The non-response adjustment removes most of the gap; raking removes the rest exactly.

## One survey: estimates against the truth

Because the population is simulated, the true values are known.

| outcome | estimator | estimate | lower | upper | truth | error | deff | covered |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Satisfied overall (share) | Unweighted | 0.616 | 0.599 | 0.634 | 0.578 | +0.038 |  | False |
| Teaching | Unweighted | 3.617 | 3.589 | 3.646 | 3.535 | +0.082 |  | False |
| Support | Unweighted | 3.485 | 3.457 | 3.512 | 3.408 | +0.076 |  | False |
| Belonging | Unweighted | 3.362 | 3.331 | 3.393 | 3.312 | +0.050 |  | False |
| Workload | Unweighted | 3.401 | 3.371 | 3.431 | 3.388 | +0.013 |  | True |
| Satisfied overall (share) | Design weights | 0.606 | 0.585 | 0.626 | 0.578 | +0.027 | 1.94 | False |
| Teaching | Design weights | 3.572 | 3.539 | 3.605 | 3.535 | +0.037 | 1.89 | False |
| Support | Design weights | 3.472 | 3.440 | 3.504 | 3.408 | +0.064 | 1.92 | False |
| Belonging | Design weights | 3.420 | 3.385 | 3.455 | 3.312 | +0.108 | 1.87 | False |
| Workload | Design weights | 3.417 | 3.383 | 3.452 | 3.388 | +0.029 | 1.90 | True |
| Satisfied overall (share) | + non-response | 0.600 | 0.579 | 0.622 | 0.578 | +0.022 | 1.67 | False |
| Teaching | + non-response | 3.578 | 3.543 | 3.613 | 3.535 | +0.043 | 1.62 | False |
| Support | + non-response | 3.466 | 3.432 | 3.501 | 3.408 | +0.058 | 1.68 | False |
| Belonging | + non-response | 3.392 | 3.354 | 3.430 | 3.312 | +0.080 | 1.64 | False |
| Workload | + non-response | 3.412 | 3.376 | 3.449 | 3.388 | +0.024 | 1.65 | True |
| Satisfied overall (share) | + raking | 0.598 | 0.577 | 0.620 | 0.578 | +0.020 | 1.70 | True |
| Teaching | + raking | 3.577 | 3.542 | 3.612 | 3.535 | +0.042 | 1.65 | False |
| Support | + raking | 3.464 | 3.429 | 3.499 | 3.408 | +0.056 | 1.71 | False |
| Belonging | + raking | 3.387 | 3.349 | 3.425 | 3.312 | +0.075 | 1.63 | False |
| Workload | + raking | 3.409 | 3.372 | 3.446 | 3.388 | +0.021 | 1.66 | True |

For overall satisfaction, the unweighted estimate is 61.6% against a true 57.8%. Weighting brings it to 59.8%, but not all the way. One survey cannot show whether the remaining gap is chance or bias; the [Monte Carlo study](montecarlo.md) answers that.

## Groups

![Belonging by group](figures/domains.png)

| outcome | group | level | estimate | lower | upper | truth | deff |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| Belonging | level | PG | 3.244 | 3.202 | 3.286 | 3.152 | 1.18 |
| Belonging | level | UG | 3.428 | 3.381 | 3.476 | 3.358 | 1.22 |
| Belonging | load | Full-time | 3.446 | 3.404 | 3.488 | 3.387 | 1.64 |
| Belonging | load | Part-time | 3.168 | 3.081 | 3.255 | 3.031 | 1.70 |
| Belonging | residency | Domestic | 3.427 | 3.387 | 3.467 | 3.356 | 1.59 |
| Belonging | residency | International | 3.209 | 3.103 | 3.315 | 3.117 | 1.71 |
| Satisfied overall (share) | level | PG | 0.620 | 0.596 | 0.644 | 0.576 | 1.20 |
| Satisfied overall (share) | level | UG | 0.592 | 0.565 | 0.620 | 0.579 | 1.24 |
| Satisfied overall (share) | load | Full-time | 0.609 | 0.584 | 0.633 | 0.591 | 1.68 |
| Satisfied overall (share) | load | Part-time | 0.561 | 0.511 | 0.611 | 0.533 | 1.76 |
| Satisfied overall (share) | residency | Domestic | 0.603 | 0.580 | 0.627 | 0.588 | 1.66 |
| Satisfied overall (share) | residency | International | 0.576 | 0.517 | 0.636 | 0.535 | 1.73 |

**Gaps between groups**, estimated against true:

| outcome | gap | estimated | true | error |
| :--- | :--- | ---: | ---: | ---: |
| Satisfied overall (share) | Domestic minus International | +0.027 | +0.054 | -0.027 |
| Belonging | Domestic minus International | +0.218 | +0.239 | -0.021 |
| Satisfied overall (share) | Full-time minus Part-time | +0.048 | +0.058 | -0.010 |
| Belonging | Full-time minus Part-time | +0.278 | +0.357 | -0.079 |
| Satisfied overall (share) | PG minus UG | +0.028 | -0.003 | +0.031 |
| Belonging | PG minus UG | -0.184 | -0.206 | +0.022 |

Hidden non-response does not shift every group by the same amount, so gaps between groups can be biased too. Here the full-time versus part-time gap in belonging is estimated at 0.28 against a true 0.36. Comparisons between groups are not automatically safer than levels.

## Items

Share agreeing (agree or strongly agree), final weights.

| outcome | text | estimate | lower | upper | truth |
| :--- | :--- | ---: | ---: | ---: | ---: |
| T1 | Staff explain things clearly. | 58.8% | 56.6% | 60.9% |  |
| T2 | Staff make the subject interesting. | 59.9% | 57.7% | 62.0% |  |
| T3 | I receive helpful feedback on my work. | 59.1% | 56.9% | 61.3% |  |
| T4 | Assessment tasks are clearly explained. | 60.0% | 57.8% | 62.1% |  |
| S1 | I can get help from staff when I need it. | 54.6% | 52.3% | 56.8% |  |
| S2 | Student support services meet my needs. | 53.2% | 50.9% | 55.4% |  |
| S3 | I know where to go for help with my studies. | 54.2% | 51.9% | 56.4% |  |
| S4 | Library and online resources support my learning. | 55.7% | 53.5% | 57.9% |  |
| B1 | I feel part of a community of students. | 51.3% | 49.1% | 53.5% |  |
| B2 | I have other students I can study with. | 53.6% | 51.4% | 55.8% |  |
| B3 | I feel welcome at The University. | 51.3% | 49.1% | 53.5% |  |
| B4 | I feel I belong here. | 50.8% | 48.6% | 53.0% |  |
| W1 | I can keep up with the workload. | 52.2% | 50.0% | 54.5% |  |
| W2 | Deadlines are spread out reasonably. | 53.7% | 51.5% | 55.9% |  |
| W3 | The workload is unmanageable. | 19.2% | 17.5% | 21.0% |  |
| W4 | I have enough time to study well. | 52.5% | 50.3% | 54.7% |  |
| overall | Overall, I am satisfied with my experience at The University. | 59.8% | 57.7% | 62.0% |  |

