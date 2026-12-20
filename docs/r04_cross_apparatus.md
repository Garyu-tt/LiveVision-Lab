# R04 — cross-apparatus transfer and seeded template reference benchmark

2026-12-20 UTC. Engineering hypothesis: a detector frozen on the orange bob
in R03 may fail on a different physical apparatus; a generic first-frame-seeded
fixed-template baseline may recover some externally annotated positions.
This is a transfer stress test, not a pre-registered LV-P01 hidden-length run.

Source: Andrzej Morawa and Karol Strama, *Double Pendulum Tracker Experiment*
(2019, archive updated 2023-04-26), https://www.compadre.org/osp/items/detail.cfm?ID=15023
Archive: https://www.compadre.org/osp/document/ServeFile.cfm?ID=15023&DocID=5060&TrackerSet=1
Source page states GNU GPL v3. Archive SHA-256:
625fc0f3fc863b9ec0aa02dc8dfc629c3d5a72b0ed638bb99ab41427c40ae9c2.
Source video and annotation XML remain local; no original footage, source
documents or complete external annotation table redistributed. The source
license remains separate from the original MIT lab code. Published results
are derived tracking outputs and aggregate comparisons, with attribution.

The archive contains one physical double-pendulum video (1280x720, 1402
frames), with two Tracker PointMass annotation tracks. Source is a separate
apparatus from R03, not multiple independent trials. The annotations are
external image coordinates, not encoder measurements. Frame count, start
index and step size match the archived clip. No independent pixel-accuracy
calibration or hidden-length truth.

## Frozen transfer and baseline

First ran unchanged R03 orange detector with original thresholds and ROI,
resizing to the original 320x256 analysis dimensions, from locally committed
script 21b0cd7. All 1402 frames abstained with no_candidate. This intentionally
out-of-domain transfer is not a failure of its original orange-bob use case.
No threshold changes or reference-based selection.

A separate, explicitly exploratory baseline uses grayscale 640x360,
one 19x19-pixel fixed template per point initialized from the published
frame-zero annotation, local search radius 40, normalized cross-correlation
threshold 0.65, peak margin 0.03 and minimum patch std 5. No template updates,
reinitialization or use of later reference coordinates during prediction.
Parameters chosen by assistant without tuning on later annotations. First
reference coordinates were inspected prior to this baseline; frame zero is
excluded. Frozen code commit 1555669; predictions committed e547b22 before
scoring. Scoring uses archived pixel positions and 10 native-pixel tolerance
(5 at analysis resolution). Only annotated post-seed frames are included
in the denominator, abstentions count as unsuccessful; no frame-level IID
inference. The 10 missing reference frames per point are not silently treated
as misses, and accepted predictions without references are reported.

| Point | Reference frames | Accepted with reference | Within 10 px / all reference | Abstained with reference | Median error accepted (native px) |
|---|---:|---:|---:|---:|---:|
| A | 1391 | 899 | 856/1391 (61.54%) | 492 | 4.668 |
| B | 1391 | 1068 | 930/1391 (66.86%) | 323 | 5.824 |

Combined descriptive counts: 1786/2782 (64.20%) within tolerance, 815
abstentions and 181 accepted outside tolerance. The 95th percentile error
among accepted annotated positions is 9.925 px (A), 12.349 px (B).
There are 19 accepted predictions without references. The initial reference
is not an independent prediction. No claim of automated initial detection
or correctness of the reference labels. Both points and all frames come
from the same video.

Preserve failure and all predictions in results/r04_frozen_transfer.json,
results/r04_seeded_template.json and results/r04_reference_score.json.
Digests: transfer 4ded1b8148ebf4a33271558537c050fd5fc42be3635189eea4457a485922cbb2;
seeded 94f997108855f45e21e4d3fa68afcdf7c3991dc022afd33b048e88ba6df9cd2e.
No changes to frozen R03 detector. One initial metadata-inspection terminal
command failed due to shell quoting; corrected without changing data.
Separate finite run in isolated worktree using existing Windows Python,
FFmpeg and NumPy; not a registered worker job. Existing installation and
services left unchanged; start-of-run worker/dashboard running, heartbeat
fresh, inbox empty, SQLite quick_check ok. No packages installed, no paid
expense, no casino material.

## Next gate

Do not tune and call the same video independent confirmation. Consider a
new frozen tracker with geometric/rotation invariance and explicit recovery;
qualify on a separate annotated apparatus. The Mendeley dataset
https://doi.org/10.17632/z4hvxjgtbz.2 (2020-05-30, CC BY 4.0) offers
encoder data and high-speed video but the original video is 6.77 GB;
not downloaded this cycle to avoid unnecessary resource usage. Investigate
synchronized reference feasibility before acquisition. Original LV-P01
still needs randomized measured covered-length sessions and human responses.
