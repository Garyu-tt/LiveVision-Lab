# R35 — LV-P01 analytic period-separation feasibility

Date: 2026-12-28 UTC. This is a pre-collection analytic design check, not a physical experiment, dataset result, model evaluation, or protocol freeze.

## Question

Before asking an owner to build and record the proposed 20 cm / 40 cm pendulum, does the current 8 s recording / 6 s analysis window contain enough ideal oscillation signal to distinguish the two lengths at 30 fps? Is the proposed 2–3 cm linear release displacement likely to create a meaningful finite-amplitude confound?

## Method

Use the exact finite-amplitude period of an ideal simple pendulum:

T = 4 sqrt(L/g) K(k), where theta0 = asin(x/L), k = sin(theta0/2), and K is the complete elliptic integral of the first kind. K is evaluated using the arithmetic-geometric mean. This avoids treating the small-angle approximation as exact.

Inputs are the draft protocol values only: L in {0.20, 0.40} m; horizontal displacement x in {0.02, 0.03} m; g=9.80665 m/s²; 6 s analysis window; 30 fps. The calculation assumes a point bob, rigid fixed pivot, planar motion, no damping, no drive, and a taut massless string.

## Results

| Length | Displacement | Initial angle | Period | Cycles in 6 s | Samples / period at 30 fps |
|---:|---:|---:|---:|---:|---:|
| 0.20 m | 0.02 m | 5.739° | 0.897857 s | 6.683 | 26.94 |
| 0.20 m | 0.03 m | 8.627° | 0.898567 s | 6.677 | 26.96 |
| 0.40 m | 0.02 m | 2.866° | 1.269163 s | 4.728 | 38.07 |
| 0.40 m | 0.03 m | 4.301° | 1.269412 s | 4.727 | 38.08 |

The period ranges do not overlap. The minimum gap between the long and short ranges is 0.370597 s. The largest within-length period change across the proposed displacement interval is about 0.00071 s for the 20 cm pendulum and 0.00025 s for the 40 cm pendulum. Under this ideal model, the finite-amplitude correction over 2–3 cm is much smaller than the class period separation.

The six-second window contains at least 4.727 ideal cycles for the 40 cm condition. At 30 fps, even the faster 20 cm pendulum has about 27 samples per period.

## Interpretation and limitations

The draft timing and release range are analytically plausible for a period-based baseline. This does **not** show that real recordings will be separable or that a model can infer length. Real pivot compliance, bob radius, string elasticity, damping, out-of-plane motion, camera perspective, rolling shutter, frame timestamp irregularity, release impulse, and tracking noise are absent from this calculation.

A 6 s crop is only acceptable if a frozen estimator can handle partial cycles and edge effects. The protocol should explicitly record actual timestamps and measured frame rate; nominal 30 fps alone is not sufficient. The physical operator must randomize lengths within each session and keep the answer ledger separate. The camera, bob, equilibrium pixel location, background, and lighting must be matched across classes. Any failed release or setup deviation must be logged before predictions are viewed.

No change to the protocol's 360/18/80/80/200 design is justified by this analytic calculation. No threshold, model, or confirmatory endpoint was tuned. The existing protocol remains a draft and still requires owner-run physical acquisition and a blind answer custodian.

## Execution

The exact script and six tests were copied to a temporary directory on DESKTOP-PUHG2PP and executed with the existing project virtual-environment Python. All 6/6 tests passed. No installed project file, SQLite row, worker job, scheduled task, service, package, or active window was changed. The host's attempted outbound git ls-remote failed because github.com:443 was unreachable; repository content was inspected through the authorized GitHub connection instead.

No new physical sessions, frozen predictions, human comparison, chance comparison, or LV-P01 confirmatory evidence. IRIS eight held-out clips remain spent and unused; RBO July holdout remains unopened. Paid spending remains US$0 / US$300.
