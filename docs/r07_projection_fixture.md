# R07 — calibrated projection and identity assignment (synthetic)
2026-12-21. Hypothesis: rectifying candidate image coordinates into a known planar apparatus coordinate system permits physical linkage constraints to be used without assuming constant pixel distance (R06). It does not by itself establish identity or visibility.

## Method and frozen artifacts
Fixed PRNG seed 7212026; 6 conditions × 80 generated candidate sets. Known pivot and two known lengths (1, 0.7 arbitrary units), independent random joint angles; projection with q=0.64, kx=0.17, ky=-0.11 in tilted cases. Perturbed candidate coordinates, random order, optional distractors, absent marker or competing mirrored linkage. Compared ordered-pair residuals after assuming fronto-parallel camera vs supplied planar inverse projection. Same thresholds (max physical residual 0.06, best-to-second cost margin 0.02). No temporal model or detector. Score requires correct candidate IDs and both positions within 5 native pixels of synthetic ideal. Missing markers mean no valid complete pair. Thresholds, generator and comparison chosen by assistant, not a user-specified acceptance gate.

Code frozen 48dee55058c815933f4cd45085667f68ecc0ebac. Observations and predictions committed 5869dd559d5a5d43d96cf349a41c5099ac3b48ab before aggregate scoring; truth and scores committed 234fe9e49327cf104759478675b1b080bbff1beb. Truth generated in same process but not passed to assignment function; this is not independent blinding. Five deterministic guards passed. Reproduce with Node.js: node scripts/r07_projection_fixture.js predict; node scripts/r07_projection_fixture.js score. JSON predictions retain all candidate coordinates and decisions.

| Scenario | Raw correct / wrong / abstain | Rectified correct / wrong / abstain |
|---|---:|---:|
| Frontal + clutter | 74 / 0 / 6 | 74 / 0 / 6 |
| Tilted + clutter | 0 / 7 / 73 | 77 / 0 / 3 |
| Tilted, one marker absent + clutter | 0 / 2 / 78 | 0 / 10 / 70 |
| Tilted, competing mirrored linkage | 4 / 2 / 74 | 1 / 0 / 79 |
| Tilted + clutter, wrong calibration | 1 / 3 / 76 | 10 / 6 / 64 |
| Tilted, no clutter | 2 / 0 / 78 | 77 / 0 / 3 |

Each row is 80 synthetic sets, not independent physical sessions. Rectification helps on its own matched projection but makes false acceptance of distractors worse when a marker is absent (10/80 vs 2/80). Wrong calibration degrades results, and two physically plausible pairs usually cannot be resolved from geometry alone (79/80 abstentions). No probabilistic confidence claim. No new video, hidden-state inference, measured camera calibration, human comparison or local VLM inference. Retain R04 incumbent. Next gate: separately detected anchor/link evidence with explicit missing/occluded state and calibrated uncertainty; require fresh apparatus and independent measured positions before transfer claim. Do not select thresholds on this fixture then call it confirmation.

## Operations and source review
Owner endpoint returned DEVICE_OFFLINE on terminal and device-health calls; no current SQLite, inbox, scheduled task, working tree or heartbeat verification possible. No changes to installed worker or services, no download or paid expenditure. Executed finite fixture in isolated JavaScript environment, not on owner's computer. GitHub connector read current continuity/R06/worker and wrote new source and results only. Public source review 2026-12-21: MSU encoder-backed 1000 FPS data https://data.mendeley.com/datasets/z4hvxjgtbz/2 (2020-05-30, CC BY 4.0, 6.77 GB video) is already a candidate from R06; no acquisition. IBM site/repository still disagree on data license; no acquisition. On next accessible owner session inspect inbox and active services before any new work. No casino interaction.
