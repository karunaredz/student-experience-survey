# The simulated University

All data in this repository are simulated by `src/sesurvey/simulate.py` from a fixed
seed. "The University" is not a real institution. Simulating the data has one large
advantage over any real survey: the true population values are known, so every
estimate can be checked against the truth, and the whole survey can be repeated to
measure bias and interval coverage.

Every assumption is written down below. Change a number in `SimConfig` and rerun
`ses all` to see how the conclusions move.

## Population

32,000 students, each with the characteristics a student records system holds:

| Variable | Values | How it is generated |
| :--- | :--- | :--- |
| Faculty | Arts, Business, Education, Engineering, Health, Science | Shares 19%, 18%, 8%, 15%, 17%, 23% |
| Level | UG, PG | PG share 17% to 35% by faculty |
| Residency | Domestic, International | 13% of UG and 26% of PG are international, 8 points more in Business and Engineering |
| Study load | Full-time, Part-time | 18% of UG and 42% of PG part-time, more in Education, fewer among international students |
| Age group | Under 20, 20-24, 25-34, 35+ | Depends on level and load |
| First year | Yes, No | Undergraduates only, mostly those under 20 |

The 12 combinations of faculty and level are the sampling strata.

## Experience

Four latent constructs, each standard normal before group effects, correlated 0.30
to 0.55:

| Construct | Group effects (in standard deviations) |
| :--- | :--- |
| Teaching | Faculty from -0.15 (Engineering) to +0.20 (Education); PG +0.10; 35+ +0.15 |
| Support | International -0.25; first year -0.20; part-time -0.15 |
| Belonging | International -0.35; part-time -0.45; 35+ -0.20; first year -0.10; PG -0.15 |
| Workload (manageability) | Engineering -0.30, Health -0.25; part-time -0.20; PG -0.10 |

## Questionnaire

Sixteen items on a five-point agreement scale, four per construct, from an ordinal
factor model: each item's latent response is its loading (0.60 to 0.86) times the
construct plus noise, cut at fixed thresholds that put most answers on the agree side,
as in real student surveys. W3 ("The workload is unmanageable") is negatively worded:
students with a manageable workload disagree with it.

| Item | Wording |
| :--- | :--- |
| T1 | Staff explain things clearly. |
| T2 | Staff make the subject interesting. |
| T3 | I receive helpful feedback on my work. |
| T4 | Assessment tasks are clearly explained. |
| S1 | I can get help from staff when I need it. |
| S2 | Student support services meet my needs. |
| S3 | I know where to go for help with my studies. |
| S4 | Library and online resources support my learning. |
| B1 | I feel part of a community of students. |
| B2 | I have other students I can study with. |
| B3 | I feel welcome at The University. |
| B4 | I feel I belong here. |
| W1 | I can keep up with the workload. |
| W2 | Deadlines are spread out reasonably. |
| W3 | The workload is unmanageable. |
| W4 | I have enough time to study well. |
| Overall | Overall, I am satisfied with my experience at The University. |

The overall item is driven by all four constructs (weights 0.35, 0.25, 0.25, 0.20)
plus noise.

## Sample and response

- **Invitation**: a simple random sample of 800 students in each of the 12 strata, or
  all of them in a smaller stratum. Equal allocation oversamples the small
  postgraduate strata.
- **Response**: a logistic model. Older and postgraduate students respond more;
  international, part-time and first-year students respond less. Response also rises
  with belonging, by 0.15 on the log-odds scale per standard deviation. That last
  term is what makes non-response "not at random": no variable in the frame captures
  it. The intercept is set to give a 30% response rate.

## Comments

About 57% of respondents write a comment, more often when their experience is
extreme. Each comment is built from subject and predicate phrase banks for seven
topics (teaching, assessment, support, belonging, workload, facilities, online), in a
positive or negative tone. The topic leans towards the construct where the student's
experience is most extreme, and the tone follows the sign of that experience. A
quarter of comments mix two topics. Openers, closers and some all-lower-case answers
add noise.

The true topic and tone of each comment are written to a separate file, used only to
check the text analysis afterwards.

## Files written by `ses simulate`

| File | Contents | Used by |
| :--- | :--- | :--- |
| `frame.csv` | What the University knows about every student | Reference |
| `totals.json` | Population counts for weighting | R weighting |
| `sample.csv` | Invited students, response status and answers | R weighting, text |
| `comments.csv` | Respondents' comments | Text analysis |
| `population_truth.csv` | Every student's latent scores and answers | Truth and Monte Carlo only |
| `comments_truth.csv` | True topic and tone of each comment | Evaluation only |
| `simulation.json` | Seed, counts and settings | Reports |

No file is committed: `ses simulate` regenerates them identically from the seed.
