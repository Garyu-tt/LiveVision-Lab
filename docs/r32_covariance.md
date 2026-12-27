# R32 — covariance-aware uncertainty for platform subtraction

Date: 2026-12-27 UTC. Methods/engineering qualification only.

## Motivation
R31 correctly added an RSS estimate conditional on independent inputs and a conservative first-order linear bound when covariance is unknown. A remaining omission matters for the dataset's reported *object* moment of inertia: the object result is obtained by subtracting the separately calibrated platform MoI from the combined platform+object MoI. Its uncertainty is not the uncertainty of the combined value alone.

For I_object = I_total - I_platform:
Var(I_object) = Var(I_total) + Var(I_platform) - 2 Cov(I_total,I_platform).
A positive covariance reduces the variance of the difference; a negative covariance increases it. Assuming independence without evidence can therefore err in either direction.

## Implementation
scripts/r32_covariance.py propagates a supplied covariance matrix with first-order sensitivities, checks finite values, symmetry and positive semidefiniteness, and reports standard uncertainty. It also exposes a focused helper for the platform subtraction using an explicit correlation coefficient. No correlation is inferred from data.

## Validation
Six deterministic unit tests cover diagonal/RSS equivalence, positive and negative correlation behavior for a difference, rejection of non-PSD and asymmetric matrices, and invalid correlations. The tests are engineering fixtures only.

## Scientific limits
This does not estimate the covariance in the UCD experiment. The platform and combined MoI may share geometry, mass, suspension, calibration and video-derived period terms; a real budget requires the source's full measurement model and raw calibration records. Do not populate correlation=0 by default unless independence is justified. The method is not a physical result and creates no predictions.
