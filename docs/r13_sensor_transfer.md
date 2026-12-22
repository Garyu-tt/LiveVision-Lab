# R13 — external rotary-sensor trace transfer (2026-12-22)

Source: Xu et al., Damped_Pendulum_Dataset, https://github.com/EnzeXu/Damped_Pendulum_Dataset at cbf82673641ecd65e902ad5c38a048387649a2a0, Apache-2.0. Paper: https://openreview.net/forum?id=xvQYvYEGhj. Five nominal lengths, three damping settings (air only, small/large paper baffle), three repeats; PASCO PS-3220 rotary sensor. This is a new apparatus/source, not a simultaneous sensor/video evaluation. R12 candidate Amezquita et al. remains open; current catalog confirms CC BY 4.0, synchronized optical and IMU measurements but files not acquired in R13.

Protocol and adapter committed d4ecd26 before acquiring evaluation files. Excluded len1_cond1_1 after inspecting first five lines for schema; included all remaining 44 of 45 cleaned CSV files from verified pinned Git checkout. Source length file confirmed nominal lengths. OS-random order and opaque IDs, per-file SHA256 verified; R02-v1 unchanged, time/angle only, first 6s, no velocity or peak fields used by estimator. Full-file validity checks are offline, not live causal qualification. Truth file separate from prediction function but same acquisition environment; filenames/labels public, no independent custodian/blinding. No tuning. Predictions pushed c47a2c8 before scoring, row digest 9e549c5cb8340b2dfefb460b2f7eba5fc1ac80211d3f1896d4068cbfc5992297, file SHA256 c3cf63f0e9151c9797691e64b790d8f3210a7326f2f6567eaab0169ab230762f (Windows bytes). Score b5d01c735f15503fa1b9b04518dbc35affc6ed5f, score file SHA256 6c81572dc5b24e37e3e62bc46bf5b2077d4a7ea7acfc3ef942e6ef633a010f16.

| Endpoint | Value |
|---|---:|
| All-trial correct | 43/44 (97.73%) |
| Wrong / abstained | 0 / 1 |
| Short / long | 7/8 / 36/36 |
| Balanced all-trial accuracy | 93.75% |
| Majority baseline | 36/44 (81.82%) |
| Uniform expected accuracy | 50% |
| Air only / small / large baffle | 13/14 / 15/15 / 15/15 |
| Median accepted absolute nominal-length difference | 25.40 mm |

Post-score diagnostic: all 44 estimates exceed the nominal lengths (including abstention); none hit frequency-grid endpoints. Ranges of estimates in m for nominal 0.236 / 0.330 / 0.426 / 0.518 / 0.607: 0.25354–0.27826 / 0.33992–0.36071 / 0.44176–0.45998 / 0.53739–0.56191 / 0.62608–0.67889. The abstention (nominal 0.236m, air-only repeat 3) estimated 0.27826m with fit 0.99813, cross-class gap 0.14628 below unchanged 0.15. Strong systematic positive bias: classify versus measure separately. Possible finite-angle period shift, physical effective length/inertia, damping, or apparatus/calibration effects; none isolated. No post-hoc correction, no independent significance test; repeats from one setup with unknown session boundaries and imbalanced classes. Not a raw-video result, human comparison, independent LV-P01 or sensor-vs-video paired truth. Length reference is nominal, not independently calibrated. Future amplitude-aware physical model must be evaluated on fresh instrumented data, not tuned and confirmed on R13. R04 unchanged.

Operations: owner reachable; installed HEAD 5864035 clean; both tasks Running; status 2 completed, zero queued/running/failed/blocked, inbox empty, data only IRIS, read-only SQLite quick_check ok after initial shell quoting error. Direct isolated finite NumPy run in R13 worktree, because no registered sensor-trace estimation job. Source clone sparse, raw datasets/packet not committed. First local git commit lacked author identity, retried with per-command author only (no global configuration change); predictions pushed before scoring. No services restarted, packages installed, external LLM, casino collection or paid expenses. Windows R12 termination regression remains open. Next: independently synchronized optical/sensor material or original randomized physical sessions and human response collection; no reuse of R13 as fresh confirmation.
