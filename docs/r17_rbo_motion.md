# R17 — physical articulated-object RGB/motion-capture development probe

Date: 2026-12-23 UTC. Scope: exploratory engineering on one new physical recording, not LV-P01 or H1/H2 confirmation.

## Source and acquisition
Roberto Martín-Martín, Clemens Eppner and Oliver Brock, The RBO Dataset of Articulated Objects and Interactions, 2017, DOI https://doi.org/10.5281/zenodo.1036660; paper https://arxiv.org/abs/1806.06465; https://tu-rbo.github.io/articulated-objects/. CC BY 4.0, according to Zenodo API and project page. The publisher describes motion-capture-derived articulated joint state. This is a different apparatus/source from previous pendulum trials.
One relatively small single-hinge laptop recording (laptop07_o.tar.gz) selected solely on object name and byte size, designated development before scores. Downloaded through the normal public API link on owner Windows, 67,457,470 bytes. Official MD5 6648f02f97cc7694e72cbf7ab8aa0ef2 verified; locally pinned SHA-256 f8413a8744ae3e64b56f016839de9b6e6063e0560f6ed40768b833d51bee7030. No video, human imagery, source CSV or depth frames republished. Other RBO recordings not downloaded or scored. Amezquita paired pendulum catalog rechecked, no new verified bytes from that source in this run.

## Hypothesis and frozen procedure
A simple RGB temporal motion proxy should correlate with the absolute measured hinge speed, beyond a single-frame static texture control. This is a proxy, not an angle or calibrated speed prediction; hand/camera motion and illumination can dominate it. The entire image is grayscale-resized to 160x120; mean absolute successive-frame differences divided by elapsed time, averaged over nonoverlapping blocks of six frames. Static control: first-frame mean spatial gradient. Fixed window, no fitting, no object mask, no external model. 124 frames, 20 blocks, four trailing frames unused. The predictor only reads RGB members; scoring reads joint CSV separately. SHA-256 for each original RGB image and per-block proxy published; code 1e757a3 and predictions a29e915 pushed before joint values read by scoring. Prediction digest 110cd8bb2f23adf96310a638abeda979a328746b7150f32a9b45347663dce39a. Header of CSV was read for schema before freeze, public source not independently blinded. The program had access to the same archive, not a security boundary.

Reference speed: total absolute angular travel / elapsed time within each interval using linear interpolation bracketed by source samples, reject outside support or gaps above 50 ms. Spearman rank association, 1000 deterministic shuffled-proxy permutations only as descriptive chance control (not an IID test or valid temporal permutation null). No threshold tuning, no p-value. Windows are correlated and not independent physical sessions.

## Timebase discrepancy and preserved correction
Original scoring assumed ROS bag record time (%time) for joint positions, whereas RGB filename times match camera header stamps. Original score.json committed 015f1c6, not overwritten. Metadata audit: all 124 RGB camera-info header timestamps match filename timestamps within 0.500 ms; median bag minus header delay is 33.751 ms for camera info and 11.859 ms for joint state. These are message timestamp differences, not experimentally verified physical sensor offsets. Use publisher header timestamps consistently as the better-supported alternative; no motion-based offset fitting. Diagnostic code 05b37a7 frozen before alternative scoring. Independent timing anchors were unavailable; this does not qualify R16 on physical clocks.

| Metric | Original bag-time | Header-time diagnostic |
|---|---:|---:|
| Scored blocks | 19/20 | 19/20 |
| RGB motion Spearman rho | 0.703509 | 0.682456 |
| Static-edge Spearman rho | 0.798246 | 0.784211 |
| Shuffled-motion median rho | -0.008772 | -0.011404 |
| Joint max timestamp gap | 31.243 ms | 11.264 ms |

415 joint samples; first block rejected because it precedes the reference time support. Header-time shuffled 5th–95th percentiles -0.380702 to 0.373772, descriptive only. Static control outperforms temporal proxy in both analyses, so the intended superiority hypothesis is not supported. Do not select the better bag-time score, claim causality, or deploy this proxy. This recording is spent for confirmation. Next: qualify camera/joint timebase on new recordings and develop object-specific motion evidence with controls for operator/camera and session split; evaluate a frozen method on different physical sequences. LV-P01 randomized measured pendulum sessions and independent human responses remain separate requirements.

## Operations
Owner installed HEAD 5864035 clean; tasks worker/dashboard running; fresh worker heartbeat, two completed jobs, inbox empty, data only IRIS, read-only SQLite quick_check ok. Isolated detached R17 worktree at latest main, existing Python/NumPy/Pillow/SciPy; no registered RBO job kind, finite terminal run outside worker, no packages, service changes, foreground interaction or paid expenses. Initial PowerShell command was sent to cmd and corrected. No new H1/H2/human result. Budget $0 spent.
