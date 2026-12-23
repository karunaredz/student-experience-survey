# Method

What was done, why, and what it shows. Numbers are in `reports/`.

## 1. Questions

1. How satisfied are students, and how do teaching, support, belonging and workload
   differ between groups, with honest uncertainty?
2. Does the questionnaire measure four distinct constructs reliably?
3. What do students write about, and how do they feel?
4. How far can weighting be trusted to correct for who chose to respond?

The last question is the one a real survey cannot answer, because the truth is
unknown. A simulated population (see [simulation.md](simulation.md)) makes it
answerable.

## 2. Weighting

The respondents differ from the population in two ways: the stratified design
oversampled small strata, and some groups responded less. Weights are built in three
steps.

**Design weights.** Each invited student in stratum h gets N_h / n_h, the inverse of
their chance of selection.

**Non-response adjustment.** A design-weighted logistic regression models response on
faculty, level, residency, load, age group and first-year status, over all invited
students. Invitees are grouped into five classes by estimated propensity, and within
each class respondents' weights are divided by the weighted response rate (Little,
1986). Classes are preferred to dividing by each student's own propensity, because a
few very small propensities would create a few enormous weights.

**Raking.** The adjusted weights are calibrated to the population counts of stratum,
residency, load and age group by iterative proportional fitting (Deville and Särndal,
1992). The adjustment factor is bounded between 0.4 and 2.5, which limits extreme
weights without a separate trimming step.

**Cost of weighting.** Unequal weights inflate variance. Kish's approximation, 1 + CV²
of the weights, gives the design effect from weighting alone and an effective sample
size (Kish, 1992).

**Estimation.** Means, proportions and domain estimates use the survey package
(Lumley, 2004) with the stratified design and finite population correction, and
standard errors by Taylor linearisation. Raking is carried into the variance estimate
through the calibrated design.

## 3. Measurement

**Reliability.** Cronbach's alpha (Cronbach, 1951) with Feldt intervals (Feldt,
Woodruff and Salih, 1987), and ordinal omega from the factor loadings (McDonald, 1999).

**Structure.** A four-factor confirmatory model with ordinal items, estimated by WLSMV
in lavaan (Rosseel, 2012). Because the data were generated from this model, a perfect
fit is expected; the useful check is that estimated loadings recover the true ones.

**Invariance across residency.** Configural, equal-loading and equal-threshold models,
judged by the change in CFI (Cheung and Rensvold, 2002).

The factor models are fitted without weights. They describe how items relate to
constructs, a property assumed the same in respondents and non-respondents; the
weighted estimates in section 2 are the population descriptions.

## 4. Comments

**Preparation.** Lower case, stop words removed, words stemmed with the Snowball
version of Porter's algorithm (Porter, 1980), so word forms of the same term combine.

**Topics.** Non-negative matrix factorisation of the TF-IDF matrix (Lee and Seung,
1999). The number of topics k is chosen by stability under resampling (Greene,
O'Callaghan and Cunningham, 2014): for each k from 4 to 10, topics from all comments are
matched to topics from 20 random 80% subsets, and stability is the mean Jaccard overlap
of matched top terms. The rule takes the largest k within 0.05 of the most stable,
because splitting a topic is easier to correct by hand than merging two. Topic
coherence (NPMI) is reported alongside.

**Sentiment.** Two measures. VADER, a lexicon and rule-based scorer (Hutto and Gilbert,
2014). And a survey-trained score: a logistic regression on the comment text predicting
whether the student agreed they were satisfied overall, with five-fold cross-fitted
predictions so no comment is scored by a model that saw its own rating. The measure
with the higher AUC against the true tone is used in the weighted estimates.

**Weighted prevalence.** Commenters are a non-random subset of respondents, so topic
shares and mean sentiment are estimated with the survey weights, as a domain of the
respondent design.

**Evaluation.** The true topics and tones are used only after the analysis: adjusted
Rand index, normalised mutual information and purity for topics; AUC and Spearman
correlation with the student's own rating for sentiment.

## 5. Monte Carlo study

Following the design principles of Morris, White and Crowther (2019):

- **Aim**: bias, standard error and 95% interval coverage of four estimators
  (unweighted, design-weighted, non-response adjusted, raked).
- **Data-generating mechanisms**: two. MAR, where response depends only on frame
  variables; and MNAR, where it also depends on belonging (Rubin, 1976). The MAR
  propensities are the MNAR ones with the belonging term removed and the intercept
  reset, so the response rate is the same.
- **Estimands**: the population share satisfied overall, and the mean of each
  construct score.
- **Replicates**: 300 per mechanism by default (`ses weights --reps N`), each a new
  stratified sample and new responses from the same fixed population.
- **Performance measures**: bias with its Monte Carlo standard error, empirical
  standard error, mean model-based standard error, root mean squared error and
  coverage.

## 6. Results in brief

1. Under MAR, raked estimates are unbiased to within Monte Carlo error for every
   outcome, and 95% intervals cover the truth 94% to 97% of the time.
2. Under MNAR, weighting removes part of the bias but not all. For belonging, about
   0.08 points of bias remain on the 1 to 5 scale and intervals almost never cover the
   truth. No frame variable carries the missing information.
3. Model-based standard errors match the empirical spread of the estimates, so the
   intervals fail under MNAR because of bias, not because of wrong variances.
4. Gaps between groups are not automatically protected: the full-time versus
   part-time gap in belonging is underestimated in the simulated survey.
5. Reliability is good (omega 0.79 to 0.87) and the factor model recovers the true
   loadings.
6. Eight topics are found, with 82% purity against the true topics. The survey-trained
   sentiment score (AUC 0.89) beats the VADER lexicon (0.68).

## 7. What this means for a real survey

- Weight, and report the design effect and effective sample size with every estimate.
- Treat weighting as a correction for the variables you have, not for the ones you
  do not. Say so in the report.
- Look for evidence of MNAR: compare early and late respondents, follow up a sample of
  non-respondents, or link survey responses to administrative outcomes such as
  retention and grades, which are known for everyone.
- Check measurement invariance before comparing groups.
- Use the survey's own ratings to supervise comment analysis, and validate topics
  against a hand-coded sample of a few hundred comments.

## References

Cheung, G. W., & Rensvold, R. B. (2002). Evaluating goodness-of-fit indexes for testing
measurement invariance. *Structural Equation Modeling*, 9(2), 233–255.
https://doi.org/10.1207/S15328007SEM0902_5

Cronbach, L. J. (1951). Coefficient alpha and the internal structure of tests.
*Psychometrika*, 16(3), 297–334. https://doi.org/10.1007/BF02310555

Deville, J.-C., & Särndal, C.-E. (1992). Calibration estimators in survey sampling.
*Journal of the American Statistical Association*, 87(418), 376–382.
https://doi.org/10.1080/01621459.1992.10475217

Feldt, L. S., Woodruff, D. J., & Salih, F. A. (1987). Statistical inference for
coefficient alpha. *Applied Psychological Measurement*, 11(1), 93–103.
https://doi.org/10.1177/014662168701100107

Greene, D., O'Callaghan, D., & Cunningham, P. (2014). How many topics? Stability
analysis for topic models. In *Machine Learning and Knowledge Discovery in Databases*
(Lecture Notes in Computer Science, pp. 498–513). Springer.
https://doi.org/10.1007/978-3-662-44848-9_32

Hutto, C., & Gilbert, E. (2014). VADER: A parsimonious rule-based model for sentiment
analysis of social media text. *Proceedings of the International AAAI Conference on Web
and Social Media*, 8(1), 216–225. https://doi.org/10.1609/icwsm.v8i1.14550

Kish, L. (1992). Weighting for unequal Pi. *Journal of Official Statistics*, 8(2),
183–200.

Lee, D. D., & Seung, H. S. (1999). Learning the parts of objects by non-negative matrix
factorization. *Nature*, 401(6755), 788–791. https://doi.org/10.1038/44565

Little, R. J. A. (1986). Survey nonresponse adjustments for estimates of means.
*International Statistical Review*, 54(2), 139–157. https://doi.org/10.2307/1403140

Lumley, T. (2004). Analysis of complex survey samples. *Journal of Statistical
Software*, 9(8). https://doi.org/10.18637/jss.v009.i08

McDonald, R. P. (1999). *Test theory: A unified treatment*. Lawrence Erlbaum.

Morris, T. P., White, I. R., & Crowther, M. J. (2019). Using simulation studies to
evaluate statistical methods. *Statistics in Medicine*, 38(11), 2074–2102.
https://doi.org/10.1002/sim.8086

Porter, M. F. (1980). An algorithm for suffix stripping. *Program*, 14(3), 130–137.

Rosseel, Y. (2012). lavaan: An R package for structural equation modeling. *Journal of
Statistical Software*, 48(2). https://doi.org/10.18637/jss.v048.i02

Rubin, D. B. (1976). Inference and missing data. *Biometrika*, 63(3), 581–592.
https://doi.org/10.1093/biomet/63.3.581
