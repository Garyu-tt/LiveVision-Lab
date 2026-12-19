# R02 — paired-session power sensitivity, 2026-12-19

This is design planning only, not a physical or human experiment. The proposed 200 held-out physical trials (10 sessions x 20) should not be assumed sufficient for the H2 comparison.

Ran `scripts/power_design_r02.py` on the existing Windows NumPy environment without new packages or costs. 32 scenarios x 2,500 repetitions = 80,000 simulated experiments. Exact one-sided session sign-flip tail probabilities include ties and were verified against exhaustive enumeration on 50 small cases and three known cases. Code hash in `results/power_design_r02.json` is checked against the actual executed source.

The paired difference D is +1 if the model alone is correct, -1 if one fixed human comparator alone is correct, 0 otherwise. In each independent session the discordance count is Binomial(m,q); the conditional positive-sign probability has mean (1+delta/q)/2 and optional beta-distributed session effect. The specified ICC is correlation among discordant signs, not observed ICC of all D. The sign-flip test is exact under joint sign symmetry of session sums under the null; it is not automatically valid for a generic null of equal mean accuracy. No real human data, discordance, effect size or correlation estimate was used.

## Sensitivity at assumed 10 percentage point advantage

| Discordance q | Conditional sign ICC | 10 x 20 | 20 x 10 |
|---|---:|---:|---:|
| .25 | 0 | 80.16% | 84.12% |
| .25 | .20 | 56.32% | 70.52% |
| .50 | 0 | 51.96% | 55.96% |
| .50 | .20 | 25.36% | 38.88% |

For delta=.05, q=.50 and ICC=.20, power is only 11.00% vs 16.56%. Under simulated symmetric null, rejection rates were 2.84–4.72%; Monte Carlo uncertainty is retained per row. These values depend on the assumed generator, a fixed binary human comparator and the discrete test. They are NOT measurements of real model/human advantage, nor a power calculation for an average of five participants.

Recommendation: keep the current physical protocol unchanged pending development/calibration data. Before locking H2, define a practically meaningful difference, decide the human comparator and abstention scoring, estimate plausible discordance and dependence using development sessions only, and perform a sensitivity/power calculation matching that actual endpoint. Prefer more independently recreated camera sessions rather than simply more clips in each session if feasible. No post-hoc retuning on the heldout set.

## New authorized material search

On 2026-12-19, checked public candidate datasets:
- [Morpheus real-world](https://huggingface.co/datasets/physics-from-video/morpheus-real-world) declares MIT, 124 real videos including pendulum experiments. Public listing does not establish randomized hidden 20/40 cm settings or independently verified length/session labels. Candidate for trajectory robustness only until provenance is inspected.
- [IBM double-pendulum](https://ibm.github.io/double-pendulum-chaotic-dataset/) includes real high-speed videos and tracked positions; different task, license statements differ between website and repo, so verify exact distribution terms before acquisition.
- [Physics-IQ](https://github.com/google-deepmind/physics-IQ-benchmark) is real-video generation benchmark with held-out restrictions; do not use its test data for tuning. Not a substitute for LV-P01.
- [QuantiPhy](https://quantiphy.stanford.edu/) includes calibrated lab data as well as simulations and internet footage; provenance and applicable license need per-source validation.

No new physical clips were downloaded or scored. The local queue was empty, both Windows tasks running, two completed jobs, 13 existing reports, 3 hypotheses, 1 registered dataset, SQLite quick_check=ok. The remote branch already contained a separately frozen R02 trajectory-only preflight (17e167a); this contribution deliberately addresses complementary statistical design, not that experiment. No worker restart, OS setting change, or live-window interaction.
