# R24 — radial candidate geometry oracle audit (2026-12-25 UTC)

R23 failed on all 11 sampled spent June laptop07 references. Hypothesis for retrospective diagnosis: endpoint length alone explains the failure. No new model, threshold selection or predictions; no July or sensor truth accessed. R23's approximate hinge, integer angle/radius range and R22 10px tolerance retained. Code frozen fcdc13489660712e8aad058b8f382be964fed392 before execution. Enumerate the original rounded endpoint grid; for a frozen endpoint allow every compatible angle or radius (optimistic for quantization). Compare nearest achievable reference distance when changing only radius, only angle, or both. These label-dependent oracles are not deployable estimates. Four synthetic geometry checks passed.

| Method | Within 10px | Median error px | Max error px |
|---|---:|---:|---:|
| Frozen R23 candidate | 0/11 | 63.820 | 67.365 |
| Oracle radius only | 4/11 | 34.059 | 62.801 |
| Oracle angle only | 1/11 | 56.045 | 67.030 |
| Oracle unrestricted original grid | 11/11 | 0 | 0 |

All annotated target pixels are reachable within original discrete search space. Even perfect radius selection with frozen angle cannot recover 7/11, so expanding or raising radius alone is inadequate for those angles. At four late sampled frames radius oracle reaches 6px; at frame 66 radius oracle remains 62.8px away. This supports candidate ranking/identity failure, not a missing target from the search grid. It does not isolate a unique visual cause or validate the approximate hinge as physical calibration. Future panel contour geometry should explicitly distinguish interior edges from the exterior corner, with negative controls and abstention; don't tune R23 using these oracle answers. Retain R02/R04. July group untouched. No independent physical session, human/chance comparison, sensor score or H1/H2.

Input frozen predictions SHA-256 40fd24d18c5800a346f4f97145f218aa32e57336bf1fa47922c10e142b6d19ee; reference a3e9547b7f392b5e1b3634df16914e81ac950e55e02ad06525d8b49ed8342912. Score SHA-256 0a9e5192433f10afe47fc9bb97c4de0eaa2ffe27c6e44350a7aa573d1901a65d, commit 36da463f0b15b53ab00b64d25171ee8aed10e8de. Source RBO https://zenodo.org/records/1036660; only derived numeric evidence published.

Owner DESKTOP-PUHG2PP reachable again: installed HEAD 5864035 clean, scheduled worker/dashboard Running, read-only SQLite quick_check ok, two completed jobs, inbox empty, only IRIS in data, worker waiting, fresh heartbeat 2026-12-25T13:16:09.864Z. Initial jobs query used nonexistent status column; corrected to state. No owner changes or jobs. Audit finite on mirbi-linux because frozen inputs there, no registered worker job used, packages, restart, deployment, foreground control or paid expense. Next original randomized measured physical sessions, human comparison and a new geometry model with independently defined validation; do not reuse R24 as confirmation.
