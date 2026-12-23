# Measurement

*All data in this repository are simulated. "The University" is a simulated institution; see [docs/simulation.md](../docs/simulation.md).*

The questionnaire measures four constructs with four items each, on a five-point agreement scale. One workload item (W3) is negatively worded.

## Reliability

| construct | alpha | alpha_lower | alpha_upper | omega |
| :--- | ---: | ---: | ---: | ---: |
| teaching | 0.795 | 0.783 | 0.807 | 0.830 |
| support | 0.755 | 0.741 | 0.769 | 0.791 |
| belonging | 0.842 | 0.833 | 0.852 | 0.872 |
| workload | 0.805 | 0.793 | 0.816 | 0.836 |

Cronbach's alpha with Feldt 95% limits, and ordinal omega from the factor loadings below (McDonald, 1999). Omega is the better measure when loadings differ, as here.

## Confirmatory factor analysis

Four correlated factors, items treated as ordinal, estimated by WLSMV in lavaan (Rosseel, 2012).

Fit: scaled chi-square 97.3 on 98 df (p = 0.50), CFI 1.000, TLI 1.000, RMSEA 0.000 (90% CI 0.000 to 0.010), SRMR 0.012.

| construct | item | loading | lower | upper | true |
| :--- | :--- | ---: | ---: | ---: | ---: |
| teaching | T1 | +0.826 | +0.803 | +0.849 | +0.820 |
| teaching | T2 | +0.759 | +0.734 | +0.784 | +0.760 |
| teaching | T3 | +0.654 | +0.624 | +0.683 | +0.680 |
| teaching | T4 | +0.720 | +0.694 | +0.747 | +0.720 |
| support | S1 | +0.785 | +0.759 | +0.811 | +0.780 |
| support | S2 | +0.724 | +0.695 | +0.753 | +0.700 |
| support | S3 | +0.671 | +0.641 | +0.701 | +0.660 |
| support | S4 | +0.601 | +0.568 | +0.634 | +0.600 |
| belonging | B1 | +0.804 | +0.783 | +0.825 | +0.800 |
| belonging | B2 | +0.718 | +0.693 | +0.743 | +0.700 |
| belonging | B3 | +0.782 | +0.760 | +0.803 | +0.780 |
| belonging | B4 | +0.866 | +0.849 | +0.884 | +0.860 |
| workload | W1 | +0.811 | +0.788 | +0.834 | +0.800 |
| workload | W2 | +0.671 | +0.643 | +0.699 | +0.660 |
| workload | W3 | -0.724 | -0.750 | -0.697 | -0.720 |
| workload | W4 | +0.786 | +0.762 | +0.809 | +0.780 |

The true loading lies inside the 95% interval for 16 of 16 items, and the negatively worded item loads negatively, as it should.

**Read this fit with care.** The data were generated from exactly this model, so a near-perfect fit is expected. It shows the estimation code recovers known values, not that the questionnaire is valid. With real responses, the fit indices, the loadings and any cross-loadings are the evidence for or against the instrument.

## Factor correlations

| lhs | rhs | est.std | ci.lower | ci.upper |
| :--- | :--- | ---: | ---: | ---: |
| teaching | support | 0.552 | 0.515 | 0.589 |
| teaching | belonging | 0.358 | 0.318 | 0.397 |
| teaching | workload | 0.338 | 0.297 | 0.378 |
| support | belonging | 0.430 | 0.391 | 0.468 |
| support | workload | 0.314 | 0.272 | 0.357 |
| belonging | workload | 0.308 | 0.267 | 0.349 |

## Measurement invariance across residency

Before comparing domestic and international students, the items must work the same way in both groups. Three nested models are fitted: free parameters, equal loadings, then equal loadings and thresholds. A drop in CFI under 0.01 at each step supports comparison (Cheung and Rensvold, 2002).

| model | cfi.scaled | rmsea.scaled | srmr | delta_cfi |
| :--- | ---: | ---: | ---: | ---: |
| configural | 1.000 | 0.000 | 0.015 |  |
| loadings | 1.000 | 0.000 | 0.016 | 0.000 |
| thresholds | 1.000 | 0.000 | 0.016 | 0.000 |

Invariance holds, again by construction. In a real survey this step can fail, for example when an item means something different to students from other education systems, and then group comparisons on that construct are not safe.

