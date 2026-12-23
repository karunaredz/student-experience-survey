# Monte Carlo evaluation of the weights

*All data in this repository are simulated. "The University" is a simulated institution; see [docs/simulation.md](../docs/simulation.md).*

## Why

A single survey cannot tell chance from bias. Here the population is fixed and known, so the whole survey can be repeated: 300 times, each with a new stratified sample and new responses, applying every weighting step each time. That gives each estimator's bias, its true standard error, and how often its 95% interval contains the truth.

Two worlds are compared:

- **MAR** (missing at random): response depends only on characteristics in the frame (residency, load, age, first year, level, faculty).
- **MNAR** (missing not at random): response also depends on belonging itself, at 0.15 on the log-odds scale per standard deviation. This is the world the simulated survey comes from.

The average response rate is the same in both.

## Bias

![Bias by estimator](figures/montecarlo_bias.png)

Bars show two Monte Carlo standard errors either side.

## Interval coverage

![Coverage](figures/montecarlo_coverage.png)

## Full results

| scenario | outcome | estimator | bias | bias_mcse | empirical_se | mean_se | rmse | coverage |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| MAR | Satisfied overall (share) | Unweighted | +0.0098 | 0.0005 | 0.0078 | 0.0091 | 0.0125 | 85% |
| MAR | Teaching | Unweighted | +0.0453 | 0.0007 | 0.0126 | 0.0148 | 0.0470 | 9% |
| MAR | Support | Unweighted | +0.0255 | 0.0007 | 0.0129 | 0.0144 | 0.0286 | 56% |
| MAR | Belonging | Unweighted | -0.0256 | 0.0009 | 0.0151 | 0.0163 | 0.0297 | 67% |
| MAR | Workload | Unweighted | -0.0225 | 0.0008 | 0.0139 | 0.0153 | 0.0265 | 71% |
| MAR | Satisfied overall (share) | Design weights | +0.0098 | 0.0006 | 0.0104 | 0.0105 | 0.0143 | 86% |
| MAR | Teaching | Design weights | +0.0062 | 0.0010 | 0.0169 | 0.0173 | 0.0180 | 94% |
| MAR | Support | Design weights | +0.0196 | 0.0010 | 0.0170 | 0.0168 | 0.0259 | 79% |
| MAR | Belonging | Design weights | +0.0333 | 0.0011 | 0.0187 | 0.0185 | 0.0381 | 58% |
| MAR | Workload | Design weights | +0.0055 | 0.0010 | 0.0178 | 0.0176 | 0.0186 | 94% |
| MAR | Satisfied overall (share) | + non-response | +0.0001 | 0.0006 | 0.0111 | 0.0112 | 0.0111 | 95% |
| MAR | Teaching | + non-response | +0.0010 | 0.0011 | 0.0183 | 0.0183 | 0.0183 | 96% |
| MAR | Support | + non-response | +0.0014 | 0.0010 | 0.0177 | 0.0178 | 0.0178 | 96% |
| MAR | Belonging | + non-response | +0.0018 | 0.0012 | 0.0201 | 0.0197 | 0.0201 | 94% |
| MAR | Workload | + non-response | -0.0000 | 0.0011 | 0.0192 | 0.0185 | 0.0192 | 94% |
| MAR | Satisfied overall (share) | + raking | -0.0007 | 0.0006 | 0.0112 | 0.0113 | 0.0113 | 96% |
| MAR | Teaching | + raking | -0.0002 | 0.0011 | 0.0187 | 0.0184 | 0.0186 | 95% |
| MAR | Support | + raking | -0.0004 | 0.0010 | 0.0179 | 0.0179 | 0.0178 | 95% |
| MAR | Belonging | + raking | +0.0001 | 0.0012 | 0.0203 | 0.0195 | 0.0203 | 94% |
| MAR | Workload | + raking | -0.0000 | 0.0011 | 0.0196 | 0.0186 | 0.0196 | 94% |
| MNAR | Satisfied overall (share) | Unweighted | +0.0323 | 0.0004 | 0.0077 | 0.0090 | 0.0332 | 3% |
| MNAR | Teaching | Unweighted | +0.0725 | 0.0007 | 0.0128 | 0.0147 | 0.0736 | 0% |
| MNAR | Support | Unweighted | +0.0570 | 0.0007 | 0.0129 | 0.0144 | 0.0584 | 2% |
| MNAR | Belonging | Unweighted | +0.0575 | 0.0008 | 0.0147 | 0.0161 | 0.0594 | 4% |
| MNAR | Workload | Unweighted | +0.0010 | 0.0008 | 0.0137 | 0.0153 | 0.0137 | 98% |
| MNAR | Satisfied overall (share) | Design weights | +0.0325 | 0.0006 | 0.0104 | 0.0105 | 0.0341 | 14% |
| MNAR | Teaching | Design weights | +0.0341 | 0.0010 | 0.0169 | 0.0172 | 0.0381 | 50% |
| MNAR | Support | Design weights | +0.0513 | 0.0010 | 0.0169 | 0.0167 | 0.0541 | 17% |
| MNAR | Belonging | Design weights | +0.1149 | 0.0010 | 0.0181 | 0.0182 | 0.1163 | 0% |
| MNAR | Workload | Design weights | +0.0289 | 0.0010 | 0.0174 | 0.0175 | 0.0337 | 63% |
| MNAR | Satisfied overall (share) | + non-response | +0.0232 | 0.0007 | 0.0113 | 0.0111 | 0.0258 | 44% |
| MNAR | Teaching | + non-response | +0.0306 | 0.0010 | 0.0182 | 0.0182 | 0.0356 | 60% |
| MNAR | Support | + non-response | +0.0335 | 0.0010 | 0.0175 | 0.0177 | 0.0378 | 53% |
| MNAR | Belonging | + non-response | +0.0825 | 0.0011 | 0.0193 | 0.0194 | 0.0847 | 1% |
| MNAR | Workload | + non-response | +0.0231 | 0.0011 | 0.0189 | 0.0185 | 0.0298 | 75% |
| MNAR | Satisfied overall (share) | + raking | +0.0225 | 0.0007 | 0.0115 | 0.0112 | 0.0252 | 47% |
| MNAR | Teaching | + raking | +0.0296 | 0.0011 | 0.0185 | 0.0184 | 0.0349 | 62% |
| MNAR | Support | + raking | +0.0318 | 0.0010 | 0.0177 | 0.0178 | 0.0364 | 56% |
| MNAR | Belonging | + raking | +0.0809 | 0.0011 | 0.0197 | 0.0193 | 0.0832 | 1% |
| MNAR | Workload | + raking | +0.0231 | 0.0011 | 0.0193 | 0.0186 | 0.0301 | 75% |

`empirical_se` is the spread of the estimates over replicates; `mean_se` is the average standard error the survey package reported. They agree closely for the weighted estimators, so the variance estimation is sound.

## What this shows

1. **Under MAR, the weights work.** After raking, bias is within two Monte Carlo standard errors of zero for 5 of 5 outcomes and 95% intervals cover the truth 94% to 96% of the time. The non-response step alone leaves a small bias in support (+0.0014, a fraction of one standard error).
2. **Design weights alone can make things worse.** They correct for oversampling but not for who responds, and the two errors partly cancelled in the unweighted mean.
3. **Raking adds little to bias here** because the propensity model already uses the same variables. Its value is that the published totals match the population exactly, and it is robust if the propensity model is misspecified.
4. **Under MNAR, weighting cannot finish the job.** For belonging, bias falls from +0.058 unweighted to +0.081 after raking (design weights alone make it larger), and intervals almost never cover the truth. No frame variable carries the missing information. The honest response is to say so: report the result with a sensitivity analysis, and use follow-up of non-respondents or linked administrative outcomes to bound the bias.

