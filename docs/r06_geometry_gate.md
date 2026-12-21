# R06 — geometry-only gate and conservative fallback

2026-12-21 UTC. Development replay on frozen R04/R05 outputs (the same spent physical video); no new decoding, hidden-state inference or independent trial. Hypothesis: using the apparent inter-marker distance as a joint consistency check can suppress identity errors. The simpler R04 tracker remains the incumbent. No prior results rewritten.

## Frozen procedure

Code commit fa35a340637b3a26711433fcd2008bb3c25afa74; prediction commit 18b6c06c8648f3d2cc1cf8a5b15bfaf49b69cef9, before invoking reference scoring. Prediction digest 609ce2050d811890d44ca6a35718a6bff60bf14953858066a1d62c597e7b17a7. Input digests and SHA-256 files recorded, matching video identity and frame indices checked. Six guard assertions passed. Prediction reads only frozen tracks (not the reference XML); scoring independently reads the archive verified by R04's reference parser. Earlier aggregate scores and diagnostics were already known.

Seed separation 408.705 native pixels. With both predictions present, reject both if absolute separation deviation exceeds 20 native pixels (twice the individual scoring tolerance); report a separately fixed 40-pixel sensitivity case. Singles pass unchanged. Separate conservative fusion variant allows an R05 prediction to fill exactly one absent R04 point only if the other R04 point exists and the pair passes the geometry gate. Inconsistent pairs are both rejected; neither missing point is fabricated. This is postprocessing, not an actual new detector or feedback into tracking. The assistant chose these hypotheses/tolerances without owner's explicit specification; no parameter selection after scoring.

| Variant | Within 10 px / 2782 | Outside tolerance | Abstained | Errors >100 px | Wrong near other marker |
|---|---:|---:|---:|---:|---:|
| R04 incumbent | 1786 | 181 | 815 | 1 | 0 |
| R04 gate 20 | 1186 | 112 | 1484 | 1 | 0 |
| R04 gate 40 | 1755 | 180 | 847 | 1 | 0 |
| R05 original | 1215 | 716 | 851 | 202 | 57 |
| R05 gate 20 | 933 | 403 | 1446 | 48 | 6 |
| R05 gate 40 | 1113 | 503 | 1166 | 59 | 6 |
| R04 + R05 fallback 20 | 1238 | 160 | 1384 | 14 | 0 |
| R04 + R05 fallback 40 | 1829 | 284 | 669 | 17 | 0 |

All annotated post-seed points count, including abstentions. Within-10-pixel fraction for the widest fallback is 65.74% vs 64.20% incumbent (+43 correct, +103 wrong, +16 large errors). Only 74 of 178 accepted fallback positions were correct under that variant (41.57%). The stricter R05 gate removes 154 of 202 gross errors and 51 of 57 near-other wrong positions but loses 282 correct positions. It leaves single-target failures and coherent wrong pairs undetected.

The post-reveal reference diagnostic is decisive: of 1381 annotated simultaneous pairs only 731 (52.93%) have apparent separation within 20 px of the seed, 1298 (93.99%) within 40 px. Median absolute deviation 19.25 px; p95 41.38 px. A rigid physical link does not guarantee a rigid image-plane distance; perspective, out-of-plane motion or annotations may contribute. This diagnostic is not evidence distinguishing those causes. Do not equate constant pixel distance with measured geometry or identify a point from distance alone.

Decision: **do not deploy any R06 variant**. Keep R04 incumbent. Future candidates should independently detect the pivot/links, estimate image projection or provide calibrated uncertainty, and re-acquire identities from fresh image evidence. Explicitly test cases with one missing marker, both missing, coherent swaps, and projective variation; qualify on another apparatus before making transfer claims. No human comparison, independent session, local VLM inference or H1/H2 result.

## Data candidate and operations

Fresh 2026-12-21 review: IBM dataset site https://ibm.github.io/double-pendulum-chaotic-dataset/ lists CDLA Sharing 1.0; repository https://github.com/IBM/double-pendulum-chaotic-dataset says Permissive; issue https://github.com/IBM/double-pendulum-chaotic-dataset/issues/1 explicitly records discrepancy and repository was archived 2026-06-26. No acquisition, no claim of clarified asset license. Michigan State University's CC BY 4.0 dataset (Myers, Tempelman, Khasawneh, 2020-05-30, doi:10.17632/z4hvxjgtbz.2) lists encoder data and 1000 FPS video, but the 6.77 GB video remains unacquired. No fresh measured LV-P01 or human responses located in the worker inbox.

Owner Windows: installed HEAD 5864035, clean tracked working tree, two completed jobs, no active/queued jobs, fresh heartbeat, worker/dashboard Running, SQLite quick_check ok, inbox empty. Used existing Python and NumPy in new detached R06 worktree; no service changes, packages, paid expenses, GUI interaction or casino data. Direct finite computation because no geometry postprocessing job is registered in the active worker. Initial long terminal command rejected by Windows; switched to text-file write before code freeze. Git identity set only per commit. No original media or annotation tables newly redistributed. See results/r06_geometry_predictions.json and results/r06_geometry_score.json.

Reproduce on fresh outputs only: `python scripts/r06_geometry_gate.py predict`; freeze predictions; `python scripts/r06_geometry_gate.py score --data PATH_TO_R04_DATA`.
