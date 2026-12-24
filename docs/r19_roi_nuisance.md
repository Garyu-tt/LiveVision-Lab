# R19 — target ROI, global registration and nuisance controls

Date: 2026-12-24 UTC. Engineering development only.

## Hypothesis and frozen procedure
Following R18's failure of precise temporal association, test whether an independently specified target region and registration to a separate static background region can reject unrelated image changes. No physical media used. Fixed two-frame synthetic 64x48 grayscale fixture, 7 nuisance conditions, 32 paired stationary/moving target examples per condition (448 cases). Compare full-frame difference, target ROI difference, target ROI with integer translation estimated solely on a disjoint upper background patch, and the same with a fitted uniform additive brightness offset. Fixed difference threshold 8 grayscale levels for all methods; target patch, anchor, shift bounds (+/-3 px), lighting and nuisance magnitudes set by researcher. No learned weights. Static first-frame edge density checked within pairs; paired initial pixels are identical by construction. Random expected accuracy 50% on this balanced fixture.

Code committed 78053db before generation; predictions committed 5039a0f before aggregate scoring; truth and score committed d7a9642. Reproduce in a new directory with Node: `node scripts/r19_roi_nuisance.js predict predictions.json` then `node scripts/r19_roi_nuisance.js score score.json predictions.json`. Actual execution used the identical JS function in an isolated tool runtime, not the owner worker or Node CLI. Output creation is exclusive in the CLI; CLI itself not executed. IDs encode generator indices and labels, shared generator knows truth, so this is not a blind packet or independent confirmation. The predictor uses only rendered arrays for numeric features, not labels/IDs in the feature calculation.

## Outcome

Correct / 64:
| Condition | Full frame | ROI | Registered ROI | Registered + light |
|---|---:|---:|---:|---:|
| Clean | 32 | 64 | 64 | 64 |
| Camera translation | 32 | 32 | 64 | 64 |
| Operator outside ROI | 33 | 64 | 64 | 64 |
| Combined camera and operator | 32 | 32 | 64 | 64 |
| Lighting + camera | 32 | 32 | 32 | 64 |
| Occluder inside ROI | 32 | 32 | 32 | 32 |
| Local parallax | 62 | 32 | 32 | 32 |
| Total / 448 | 255 | 288 | 352 | 384 |

The registered + light variant has 224/224 moving detections but falsely reports movement on all 32 stationary target cases under occlusion and all 32 under local parallax; only 160/224 stationary cases correct. Every first-frame static feature is identical across the 224 matched pairs. Fixed threshold is not calibrated for equal sensitivity across the different spatial supports: full frame misses small target motion in clean scenes, and the aggregate comparison is diagnostic, not a fair optimized classifier comparison. No temporal velocity, camera rotation, realistic optical flow, segmentation, calibration, physical ground truth, human comparison or statistical significance claimed. Ideal anchor and additive light model match generator assumptions; local parallax and inside-ROI interference violate them. Do not deploy or promote R19. Next physical gate: on development recordings define target and background independently of joint labels, add visibility/occlusion and local reference-plane checks, then freeze and transfer to fresh separately recorded RBO sessions, comparing target vs nuisance controls, temporal shifts and human responses. RBO official documentation confirms RGB-D, rigid-part pose and joint-state motion-capture annotations, CC BY 4.0: https://tu-rbo.github.io/articulated-objects/. No new physical file acquired.

## Operations
Both authorized Alsalibi terminal and device health returned DEVICE_OFFLINE. Installed HEAD, SQLite, queue, inbox, tasks and new incoming materials could not be verified; no claim that the computer is asleep or services running. No restarts, local changes or new jobs. Isolated tool JS fixture, no owner resources or package installation; direct public Zenodo metadata request from sandbox failed DNS. No paid spending, no external LLM, no casino activity. Continue rechecking owner host, not duplicate prior work. Original randomized physical sessions and human baseline still required.
