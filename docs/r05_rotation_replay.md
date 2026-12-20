# R05 — rotation bank and bounded recovery: failed development replay

Date: 2026-12-20 UTC. Hypothesis: rotation-invariant appearance matching and a bounded wider recovery window might improve the R04 fixed-template baseline. This is a new algorithm on the **already spent R04 video**, not a new independent physical session. Prior R04 aggregate scores were known. The parameters were selected by the assistant before this replay, not calibrated; no tuning after scoring.

Code frozen in 09cfe35ec38348e051da83fe55fdbc24f49cbbe7; all frame outputs committed in 21104104b22a9ea39bc04712405442435cc027e0 before separate scoring invocation. Digest of predictions: be7f92a8bb6c7a5560e50ced8b6579d0bc129b0c887079ad2dfede17fa40cba8. The local R04 archive and video hashes were checked by the script; no source media redistributed.

Method: 12 fixed rotated versions of the frame-zero patch (30 degree spacing), circular support, masked normalized correlation, spatial peak margin, search radius 40 analysis pixels expanding to 80 after two consecutive misses. Same 640x360 analysis dimensions and 10 native-pixel tolerance as R04. No template updates or later truth during prediction. Rotation, mask and recovery changed jointly, so a causal attribution to any one change is not justified.

| Track | Reference positions | R04 within tolerance | R05 within tolerance | R05 accepted outside tolerance | R05 abstained |
|---|---:|---:|---:|---:|---:|
| A | 1391 | 856 | 411 | 236 | 744 |
| B | 1391 | 930 | 804 | 480 | 107 |
| Total | 2782 | 1786 | 1215 | 716 | 851 |

Overall success drops from 64.20% to 43.67%, including refusals. R05 has 16 accepted positions without reference and does not score those. Of 98 accepted annotated positions in expanded search, only 37 fall within tolerance; this is descriptive, not a randomized recovery intervention. A p95 accepted position error 410.31 native pixels (R04 9.92), B 17.92 (R04 12.35).

Post-reveal diagnostic: A has 197 accepted errors >100 pixels, first at frame 26, longest consecutive run 30. Of 235 incorrect A positions for which the other reference exists, 57 are within 10 px of B; this is consistent with occasional target confusion but does not explain all errors. B has five errors >100 pixels. The two targets and frames are correlated within one video. The reference tracks are external image annotations, not instrumented independent ground truth.

Decision: retain R04 as the better of these two development baselines; preserve R05 negative result. Do not deploy R05. Future candidate should enforce identity/geometry consistency and use independent detection for recovery rather than widening an ambiguous appearance search. Separate ablations on development material before new held-out apparatus. No new H1/H2 result, no local VLM inference or human comparison.

New source candidate checked: IBM Double Pendulum Chaotic Dataset (Asseman et al., 2018), https://ibm.github.io/double-pendulum-chaotic-dataset/ describes high-speed video and marker positions. Its site specifies CDLA Sharing 1.0, while repository summary https://github.com/IBM/double-pendulum-chaotic-dataset says Permissive 1.0; verify actual asset license and availability before acquisition. Not downloaded or scored. Original LV-P01 randomized measured sessions and humans remain missing.

Owner machine start check: active installed HEAD 5864035, clean tracked working tree, two completed jobs, no active/queued jobs, both scheduled tasks running, fresh heartbeat, SQLite quick_check ok, inbox output empty. Data directory contained IRIS; R04 source was in its isolated worktree. Used separate R05 worktree and existing NumPy/SciPy/FFmpeg; no service restart, paid spending, packages, casino data or GUI interaction. Direct bounded computation because no tracker job registered in active worker. No changes to running installation.

Reproduce on fresh outputs only: from repository root run `python scripts/r05_rotation_bank.py predict --data PATH_TO_R04_DATA`, commit predictions, then `python scripts/r05_rotation_bank.py score --data PATH_TO_R04_DATA`, and `python scripts/r05_identity_diagnostic.py --data PATH_TO_R04_DATA`. Scripts refuse to overwrite existing output. See R04 document for source acquisition.
