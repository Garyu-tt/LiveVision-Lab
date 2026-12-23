# R16 — independent clock-anchor alignment fixture

2026-12-23 UTC. Engineering only, not a physical or human comparison.

## Motivation and scope

The Amezquita et al. paired camera/IMU catalog (DOI 10.17632/zn5mpn79v3.1) describes concurrent sampling at 120 FPS and two nominal sensor rates, but the actual timestamp semantics, anchor availability and synchronization uncertainty are not known. Matching filenames do not establish clock alignment. Optimizing lag or time warp against held-out sensor motion could remove genuine visual errors and contaminate an independent comparison. Periodic motion alone can also leave whole-cycle offsets ambiguous.

Freeze the R16 fixture as a candidate, not an accepted dataset-specific alignment protocol. Only independently identified common timing events may fit the affine mapping from video seconds to sensor seconds. Require at least two fit and two distinct checking anchors, a fit span of at least four seconds, strictly monotone unique pairs, query and checking times bracketed by the fit range, rate within 1% of unity, and max fit/check residual at most 15 ms. Reject otherwise; never estimate lag from test motion or extrapolate silently. These thresholds are engineering choices, not calibrated for the inaccessible dataset. An actual source with a documented hardware timebase may need a distinct, pre-frozen protocol. All anchors can share the same systematic offset or be misidentified consistently; the guard cannot detect this. Unobserved between-anchor clock excursions may pass. The scorer compares timestamps, not angular state.

## Frozen experiment

Code commit 943e6a2 before running; observation/prediction commit c5c38aa before scoring. Prediction digest b99cdc862e1dbc55dd83f16a5a931742659f087ae1221b023c15243905eb6e23. Synthetic deterministic seed 1616, 8 conditions x 40 cases, 201 query times per normal case, 3 ms independent anchor perturbations, 10 s span. Simulated offsets within ±350 ms, rates within ±3000 ppm (except invalid-rate case). Predictor reads only opaque IDs, timing anchor pairs and query times; scoring separately uses synthetic true timestamps. Generator and truth share a process and are not independently blinded. The predeclared invalid cases have missing anchors, one fit anchor, a 150 ms corrupted checking anchor, 75 ms sinusoidal non-affinity, 2.5% rate error, unbracketed query, or duplicate anchor. They are deliberately constructed failures, not random representative device errors.

| Condition | Accepted |
|---|---:|
| Affine | 40/40 |
| Missing | 0/40 |
| One anchor | 0/40 |
| Wrong check | 0/40 |
| Nonlinear | 0/40 |
| Bad rate | 0/40 |
| Extrapolation | 0/40 |
| Duplicate | 0/40 |

For 40 valid cases, median per-case maximum timestamp error: identity 198.975 ms, first-anchor offset-only 18.884 ms, affine 1.743 ms. Worst values: 370.056, 31.596 and 3.354 ms respectively. 280/280 invalid fixtures rejected, not a demonstrated real-world failure-detection rate. No motion predictions, independent sensor validation, model speed, H1/H2 or human result.

## Operations and source status

Owner Windows installed HEAD 5864035 clean; both tasks Running; read-only SQLite quick_check ok after initial shell quoting failure; two completed jobs, fresh worker heartbeat, inbox empty, data only IRIS. Direct finite standard-library run in detached R16 worktree; no worker kind for clock fixtures, no package install, live deployment, restart or paid expense. Current source page rechecked; no new verified physical file this run. Other reviewed pendulum source IBM still has discrepant CDLA Sharing vs Permissive statements; MSU material already cataloged, no new independent data. The Zenodo Rostock teaching dataset explicitly contains some nonmeasured values (DOI record 18184047), not qualified for physical confirmation. No attempt to circumvent download challenges. Retain R02/R04. Next: legally obtain one paired schema-development sample; establish timebase/units/anchor provenance and source-specific uncertainty before freezing a held-back sensor comparison. Original randomized LV-P01 sessions and human baseline still needed.
