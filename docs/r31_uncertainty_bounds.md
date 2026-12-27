# R31 — conservative uncertainty propagation

**Date:** 2026-12-27 UTC. Methods/engineering correction only; no physical dataset was opened.

## Motivation
R30 specified that a conservative first-order sensitivity bound should accompany the root-sum-square (RSS) estimate when covariance is unknown, but the R30 script implemented only RSS. R31 closes that implementation gap rather than presenting an independence assumption as established.

## Frozen sensitivities
For video-derived trifilar MoI, the logarithmic first-order coefficients are:
- mass +1; gravity +1; suspension radius +2; effective length -1; video period +2.

For the analytically implied period:
- independent analytical MoI +1/2; effective length +1/2; mass -1/2; gravity -1/2; suspension radius -1.

Gravity is included explicitly. It may be treated as negligible only when the chosen local value and its uncertainty justify doing so.

## Two outputs, distinct assumptions
1. RSS: sqrt(sum((c_i u_i)^2)); valid as a relative standard uncertainty only when input errors are mutually independent (or covariance terms are demonstrably negligible).
2. Conservative linear first-order bound: sum(abs(c_i) u_i); use when covariance is unknown. This is a sensitivity bound, not a 1-sigma interval or a probabilistic confidence interval.

The implementation rejects missing, negative, or non-finite uncertainty inputs. It does not infer independence, estimate covariance, or read physical measurements. If covariance is known, a future version should propagate the full covariance matrix and validate it as positive semidefinite before using c^T Sigma c.

## Validation
Five unit tests cover the sensitivity coefficients, gravity contribution, RSS-vs-linear ordering, invalid inputs, and output labeling. Tests use synthetic arithmetic only. No dataset payload, video, answer key, physical session, or prediction was used.

## Scientific status
This correction improves uncertainty reporting only. It does not qualify the Trifilar dataset, produce an RGB estimate, establish independent reference provenance, or advance LV-P01 confirmation.
