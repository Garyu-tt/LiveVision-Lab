# LiveVision Lab — continuation checkpoint

Updated: 2026-12-19, Europe/Kyiv. Repository: https://github.com/Garyu-tt/LiveVision-Lab.

## Objective and authority

The owner requested an autonomous, persistent research system for inference of hidden physical state from authorized observations. Continue implementation and controlled experiments, publish source and sanitized evidence, retain failed experiments, and use local computation first. The total budget is US$300; spent US$0. Every paid expense requires separate approval. No external LLM API is needed or configured. Never automate the ChatGPT website or bypass service limits.

There must be no bets, gaming decisions, deposits, casino automation, or interference in third-party games. Read-only inspection of a VBET screen was authorized and is documented in `docs/Live_Table_Assessment.md`. That inspection does not authorize collecting or publishing a casino video dataset. The local project does not ingest that stream.

## Start here

1. Read this file, `results/iris_pilot/README.md`, `docs/local_vlm_run.md`, and `docs/operations.md`.
2. Inspect the existing installation at `%USERPROFILE%\Documents\LiveVision-Lab`. Use its `.venv\Scripts\python.exe` from the repository directory. Do not reinstall the system or overwrite local changes.
3. Check `git status --short`, scheduled tasks `LiveVisionLab-worker` and `LiveVisionLab-dashboard`, and `state/livevision.sqlite3`. The loopback dashboard is http://127.0.0.1:8765 and the independent observation simulator is http://127.0.0.1:8765/cardlab.
4. Check heartbeat age, job states, changed input hashes, checkpoints, and logs before restarting or submitting work. Never duplicate a job whose outcome is uncertain.
5. Use the `backup` CLI for a live SQLite backup. Do not copy a live WAL database as a single file.

The owner computer can be busy with other projects. Prefer background terminal/file operations and do not seize the active browser or click stale coordinates. GPU-server inventory was incomplete because authorized endpoints timed out; do not infer availability from old notes.

## Implemented

Local vision (FFmpeg/NumPy/Pillow), optional local VLM adapter, SQLite experiment queue with leases and fencing, trial checkpoints, immutable hypothesis specifications, dataset manifests and blind packets, descriptive/calibration/cluster statistics, read-only dashboard, and a standalone card-observation simulator are present. The worker accepts only four registered job kinds and has no arbitrary shell executor or external model endpoint.

The Windows tasks run with the current user's limited interactive token and start at logon. No SYSTEM task, firewall modification, or power-policy modification was made. A sleeping/offline/logged-out host is not promised to compute. ChatGPT itself is not a resident process. A separate supported ChatGPT research-review task was created for approximately every six hours, at 03:12, 09:12, 15:12 and 21:12 Europe/Kyiv. Review scheduling is distinct from the continuously waiting local worker; inspect its actual outcome on a subsequent run.

## Confirmed engineering qualification

The existing suite passed 38/38 tests after the final Windows file-commit compatibility change. A native Windows worker was stopped during a 400-trial synthetic fixture, restarted, and resumed after lease expiry. It completed with attempts=2, 401 checkpoints (400 trials plus input commitment), exactly one result, and the original first-trial checkpoint unchanged. This tests queue recovery, not scientific perception. The deliberately injected 100 ms delay is not model latency. A real computer reboot and power-loss/NTFS durability test were not performed.

The licensed acquisition helper downloaded and verified all 12 selected IRIS recordings on the owner computer: 263,659,161 bytes. `scripts/bootstrap_state.py --enqueue-media` imports the published evidence idempotently and, when all verified media are present, registers the source manifest and enqueues one bounded local feature replay. Before running it again inspect the job with dedupe key `owner-iris-features-r01`.

That replay completed on 2026-12-19: 12/12 clips extracted, zero failures, 13 checkpoints, one attempt. Repeating bootstrap returned the same job ID. The dashboard contained 13 reports, 3 hypotheses and 1 dataset; the worker was waiting with a fresh heartbeat. A consistent SQLite backup at `state/backups/R01-20261219.sqlite3` passed `PRAGMA quick_check`. Detailed sanitized evidence: `results/windows_deployment.json`.

## Research findings and strict limits

**IRIS-P01**: 4 development and 8 held-out recordings from two class-confounded capture setups. Real physical data; models received 16-frame measured-radius silhouette sheets, not raw video. Height labels are 0.50 m versus 1.50 m from the source authors. Foreground scale/position/texture normalization does not establish independent-session generalization. Offline preprocessing uses a later reference frame and is not a causal live predictor.

- Native ChatGPT: 8/8, Brier 0.02250; subjective probabilities, committed before truth.
- SmolVLM2-500M corrected token-family adapter v2: 4/8, Brier 0.25647; real local CPU inference, uncalibrated conditional scores.
- Frozen initial-contraction estimator: 4/8, Brier 0.31250.
- Uniform p=0.5 baseline: 4/8, Brier 0.25000.
- Raw static size/background controls: 8/8 each; evidence of capture shortcuts.
- The first SmolVLM scoring adapter produced 6/8 but omitted whitespace-prefixed answer tokens. Preserve it as a failed adapter experiment, never promote it as the qualified local-model score. v2 was a separately committed exploratory correction, not replacement of v1.
- Seven video conditions yielded 56 evaluations of the same eight source clips. At 15 fps the frozen 50 ms estimator abstained on all eight. Other results were nonmonotonic; they do not prove compression helps in general.

There is no human-observer result, no newly assembled physical apparatus, no defensible IID p-value, and no verified superhuman result. The public dataset may also have been seen during training. **The eight published holdout trials are spent.** Do not reuse them as fresh confirmation after changing prompts, thresholds, or models.

**CARD-NULL-P01**: 128 pairs / 256 synthetic PNG observations. Each pair has different hidden color but identical PNG bytes and decoded pixels; metadata is empty. This establishes a constructed identifiability control, not a measured model score. A clean visible-region detector found 3/3 cards and failed at brightness 0.35 (0/3). The browser Canvas and Python Pillow renderers are separate implementations. The simulator does not implement a blackjack decision engine or advise play.

## Frozen evidence

Public sanitized results: `results/iris_pilot/` and `results/cardlab_null.json`.
Pinned source manifest: `experiments/iris_pilot_manifest.json`.
Historical exact source, prompts, model output and contact sheets are retained in the Library source/evidence archive. Do not rewrite original commitments.

| Commitment | SHA-256 |
|---|---|
| Frozen physical protocol file | `061a6f6edcc8ace318f8550bf814104970dfc1652fb73cfa0bfae99f1f9dbab9` |
| Frozen preprocessing configuration | `ebefa90cad2086ef1c5851f320e40d24babde9a5bbeff1d41224e92e591b7948` |
| Native ChatGPT predictions | `89676ac4ad3f18f54976479b99c43b034cc979ff25539d475601b19b1a950b35` |
| SmolVLM failed v1 predictions | `29816fc43747ed307c241392f9d1aae82a032858d46779b3768d31a028b47362` |
| SmolVLM corrected v2 predictions | `0d698f8527d2a4faed42227435e06874be546aeb475ac01d0fd6cb633765e14f` |
| Video ablation predictions | `bb2e3d1e4b54d79eaaea2958d983f8c1cc1a0f2dddce430029011f66fd36d8cb` |

IRIS revision: `d880e23bdd462f9f64e09fada43d250ac309cfa2`, CC-BY-NC-4.0 with attribution. Source code is MIT. Keep external data/model licenses separate. No casino recording/account screenshot belongs in the public repository or evidence archive.

## Next research work

1. Inspect the completed owner-local feature replay and new incoming material. Do not repeat this finished replay without a concrete new reproducibility question. It is deployment qualification, not a fresh independent accuracy experiment.
2. Collect new authorized physical sessions using `docs/physical_protocol.md`: randomize hidden pendulum length within each session, match visible equilibrium/scale, retain ground truth separately, and freeze processing before a session-disjoint test. Planned 360 trials in 18 sessions, including 200 held-out trials; these counts are a protocol, not completed data.
3. Obtain human responses to the same blinded stimuli before making a human-superiority claim. Use paired trials and session-aware uncertainty. Avoid post-hoc selection of only confident/visible cases.
4. Run the existing small VLM on the verified RTX 3050 only after checking resources and compatibility, in an isolated environment. No inference-speed claim follows from the CPU run. Qwen3-VL-2B is a candidate, not an already qualified result; evaluate against a new frozen test if hypotheses change.
5. Continue negative controls, nuisance controls, temporal-order interventions, and resolution/FPS/codec stress tests. Prefer information-content and robustness questions over ever larger models on this spent pilot.

Unsuccessful trials and inability to obtain required material are valid recorded outcomes. Keep the distinction between an operational system and a scientifically established capability explicit.

## R02 statistical design checkpoint (2026-12-19)

Independent paired-session power sensitivity ran on existing Windows NumPy: 32 scenarios, 80,000 simulated experiments, exact sign-flip verified against enumeration. See `docs/power_design_r02.md`, `scripts/power_design_r02.py`, and `results/power_design_r02.json`. At an assumed 10 pp advantage, 10 x 20 held-out trials have simulated power 25.36–80.16% depending on discordance and within-session sign dependence; 20 x 10 yields 38.88–84.12%. This is design-only, not physical evidence or a human comparison. Keep protocol unchanged until development/calibration data and a defined H2 endpoint justify a frozen design. New public data candidates reviewed but not qualified as matched physical LV-P01 inputs. Local worker healthy, no incoming new material; no need to replay IRIS. Existing frozen R02 trajectory preflight is a separate contribution; check its current results before touching it.

## R02 trajectory preflight execution (2026-12-20 UTC)

Executed the existing frozen script from 1735a53 on owner Windows, Python 3.14.5 / NumPy 2.4.2, without changing its configuration. 360 synthetic trajectories, 160/160 accepted correct across 30/15/5 fps and jitter/dropout; all 200 high-noise, short, static, noise-only and shuffled fixtures abstained. Five input guards passed. No physical video, local VLM inference, human measurements or probability calibration. Generator matches estimator and truth is generated in-process, so this is engineering only. Preserve the full predictions and truth in results/pendulum_preflight_r02.json; prediction digest 436f79679a16bd5ae33a950816414d14db2492bbc10456f2f13526613105d106. Next step: independently acquired physical traces / pixel-tracking qualification and human endpoint; do not rerun this fixture as new evidence. Owner worker and dashboard healthy, SQLite quick_check ok, inbox empty. No service restart, paid spending or package install.

## R03 physical pixel-tracking checkpoint (2026-12-20 UTC)

Read docs/morpheus_pixel_r03.md and results/morpheus_pixel_r03.json. Downloaded three SHA-256 verified, MIT-indicated Morpheus physical videos into the isolated R03 worktree (17,469,966 bytes); source revision 3100bb28926231bd7127d0df8d569329675d44c8. Frozen color/shape detector after development clip 1, commit 1fece885bf024b07054798ef919cd298eb60c0bd. Held-back clips 2 and 3: 868/870 accepted frames, 12/12 approximate visual-reference checks within 5 px (median 0.873 px); no independently measured positional truth. Same-index accepted positions in clips 2 and 3 are within 5 px on 94.17% of 429 comparisons: strong dependence warning, not proven duplicates. Treat all three as one apparatus development group; visible rod/pivot, no measured length labels, no human comparison, no H1/H2 result. Preserve all frame records and reference annotations; do not repeat as new evidence. Next gate: separately acquired setup with independent position references or new LV-P01 measured/randomized/covered physical sessions. Existing Windows installation remains at 5864035; worker/dashboard healthy, inbox empty, SQLite quick_check ok at start, no service restart or install. Direct finite run in isolated worktree; no registered queue job for this tracker. Paid spending remains zero.

## R04 cross-apparatus checkpoint (2026-12-20 UTC)

See docs/r04_cross_apparatus.md. Separate public physical double pendulum (Morawa and Strama, GPLv3 source), 1402 frames, two external Tracker reference tracks. Frozen R03 detector abstained on all 1402; preserve failure. Separate fixed-template NCC baseline initialized with reference frame zero only, predictions committed e547b22 before scoring: A 856/1391, B 930/1391 reference frames within 10 native px, combined 815 abstentions and 181 accepted outside tolerance. One video, correlated points, image annotations not instrumented truth, no hidden-length or human comparison. No tuning on this spent reference for confirmation. Next gate: new rotation-tolerant tracker and separate reference apparatus or original measured LV-P01 sessions. Worker/dashboard healthy, SQLite quick_check ok, inbox empty at start; isolated finite Windows run without service changes, packages or paid expenses. Source media/XML remain local. See results/r04_frozen_transfer.json, results/r04_seeded_template.json and results/r04_reference_score.json.


## R05 rotation/recovery failure (2026-12-20 UTC)

See docs/r05_rotation_replay.md. On the already revealed R04 development video, fixed 12-angle circular-mask NCC bank plus bounded expanded search regressed from 1786/2782 (64.20%) to 1215/2782 (43.67%) within 10 native px; 716 accepted errors, 851 abstentions. A: 197 accepted errors over 100 px, 57 wrong predictions within 10 px of B when other reference exists. Code frozen 09cfe35, predictions committed 2110410 before scoring; digest be7f92a8bb6c7a5560e50ced8b6579d0bc129b0c887079ad2dfede17fa40cba8. Preserve all results, do not deploy R05. R04 is the better development baseline; next investigate identity/geometry constraints and independent detection for recovery, with separate ablations and new apparatus for confirmation. IBM 2018 physical marker-video dataset candidate needs license and asset availability verification; not acquired. No new independent session, hidden-state or human result. Local services healthy at start, clean installed HEAD 5864035, SQLite ok, no queued jobs, inbox empty. Separate bounded run in R05 worktree, no packages, service changes or paid spending.

## R06 geometry gate and fallback (2026-12-21 UTC)

See docs/r06_geometry_gate.md. Frozen R04/R05 tracks, six geometry/fallback variants, no fresh video. Code fa35a34; predictions 18b6c06 before scoring; digest 609ce2050d811890d44ca6a35718a6bff60bf14953858066a1d62c597e7b17a7. R05 20px gate reduces >100px errors 202 to 48 and wrong-near-other 57 to 6, but loses 282 correct points. R04 plus 40px-gated R05 fallback 1829/2782 vs incumbent 1786, adds 103 wrong and 16 gross errors. Only 731/1381 external simultaneous reference pairs within 20px of seed separation, 1298 within 40px; median deviation 19.25px. Constant image separation is not reliable physical constraint. Do not deploy; retain R04, investigate independent pivot/link detection and projection-aware identity/reacquisition; new apparatus before transfer claims. IBM license discrepancy reconfirmed; no acquisition. No new physical session or human result. Local services healthy at start, inbox empty, SQLite ok; direct isolated replay, no packages, service changes or paid spending.


## R07 projection-aware identity fixture (2026-12-21 UTC)

See docs/r07_projection_fixture.md. Host terminal and health returned DEVICE_OFFLINE; current worker/dashboard/SQLite/inbox unverified, no restart or deployment. Isolated JavaScript synthetic fixture, 480 candidate sets, 5 guards, code 48dee55, predictions 5869dd5 before aggregate scoring, scores/truth 234fe9e. Correct rectification on tilted clutter 77/80 vs raw 0/80; no-clutter 77/80 vs raw 2/80. Missing marker with clutter produces 10/80 false complete pairs vs raw 2/80; mirrored competitor 79/80 rectified abstentions; wrong calibration only 10/80 correct, 6 wrong. Known pivot/lengths and supplied camera model; no video or independent blinding, no H1/H2 or human result. Retain R04. Next: independent anchor/link evidence, explicit missing/occluded states and calibration uncertainty, then independent measured apparatus. MSU encoder video candidate unchanged (6.77 GB); IBM discrepancy unchanged, no acquisition. No paid spending. Recheck installed state and incoming materials once owner endpoint reachable. No duplicate job or changes to local system.


## R08 temporal identity / explicit visibility fixture (2026-12-21 UTC)

Read docs/r08_temporal_visibility.md and results/r08_temporal/score.json. Owner endpoint reachable again; installed HEAD 5864035 clean, worker/dashboard running, fresh heartbeat, 2 completed jobs, inbox empty, data root only IRIS, read-only SQLite quick_check ok. Initial shell quoting corrected. Finite isolated Windows Python run, no service restart, install, new expense, or active-window interaction. Code frozen 78efba8, observations/predictions 3f96779 before scoring, truth/score 8c86ad8; prediction SHA-256 9af07a3c888c39ea61bc6a9c187aa2d45872aa09b44eefa30dd0c63b1cb53594. 72 synthetic sequences, 2232 post-seed frames, 4200 visible and 264 hidden point opportunities per variant, six guards passed. Geometry / temporal / temporal+cue-recovery visible correct 3624 / 3755 / 3333, wrong 16 / 5 / 58; ordinary occlusion false-visible 18 / 5 / 2 of 132; plausible impostor 108 / 112 / 65 of 132. Appearance shift 252/744 correct with fixed cue vs 737 without; motion jump 520/744 temporal vs 647 geometry. Appearance cue synthetic, cue-matched impostor confounded with hidden identity parity, cue variant also changes long-gap recovery; no independent blinding, video, new physical session or human result. Retain R04. Next: separate cue and recovery factors, explicit unobserved vs uncertain/reacquired state, counterfactual identical histories, externally labeled visibility sequences. TAP-Vid 2022 point tracks/occlusion candidate (annotations CC BY, source-specific video licenses), TAPVid-MV candidate (CC BY-NC plus source terms); neither acquired or qualified for LV-P01. Original measured/randomized physical sessions and human responses remain required. Do not replay R08 as independent confirmation. Worker has no registered multi-object scoring kind; direct bounded run, no duplicate job.
`r`n## R09 pixel counterfactual identity (2026-12-21 UTC)`r`nSee docs/r09_pixel_identity.md and results/r09_pixel_identity/score.json. 256 synthetic three-frame histories / 128 pairs, 215 verified PNGs. Code 02f315e, observations/predictions e7a7ac8 before score; prediction digest f1ceaaf7f7d5175c42d7f06e020b2656486e561c15fa533719dbb138ba97cbb9. 64 pairs with opposite physical identity but identical pixels and seed; nearest side 32/64 correct in every condition; unique cue stable 64/64 correct, impostor 0/64 correct, identical/collision all abstain. Conservative identity assertion abstains all 256 by design, candidate visibility separate. No learned model, physical dynamics, independent blinding, new physical or human result. Existing Windows HEAD 5864035 clean, worker/dashboard healthy, fresh heartbeat, 2 completed jobs, inbox empty, data only IRIS, SQLite quick_check ok. Direct isolated run using existing Pillow; no restart, install, paid expense. TAP-Vid DAVIS source-specific and NC terms still require attribution check; not acquired. Retain R04; prioritize independently labeled real-video visibility and original randomized measured physical sessions over further synthetic tuning.


## R10 separate physical pulley transfer (2026-12-22 UTC)

See docs/r10_pulley_transfer.md, scripts/r10_pulley_transfer.py, results/r10_pulley/{predictions,score}.json. Newly acquired Bieniek 2019 GPLv3 pulley apparatus archive, SHA-256 3186e37020addd11e67a866d8221bdd2d0fbc2d0e78b83c83620c1c3ba011ecc, 91 portrait frames, three external PointMass annotations. Frozen R04 NCC kernel unchanged, portrait half-scale and Pillow bilinear decode adaptation; source frame-zero seeds only. Code 347549d, predictions 532ab1a before scoring 89924d9; track digest 871a952172d9c1ad14d81684a817d7daca0a48a19cf663652af9bde78277c526. A/B/C correct 29/90, 90/90, 34/90; combined 153/270 (56.67%), 58 wrong, 59 abstain; static seed baseline 64/270; C all accepted but 56 incorrect, median 23.02px. One new physical recording, not independent frame samples, no sensor ground truth, hidden-length or human result. Retain R04, no deployment; this record is now spent for confirmation. MSU Myers et al. dataset 7yd2ntbh3w.1 public file metadata confirmed two small encoder/video-derived trace archives (8,991,529 bytes total), but first download blocked by browser challenge; no verified file, no bypass/full video acquisition. Candidate for instrumented comparison remains open; dataset CC BY 4.0, paper GPLv3 design-file table, check license before redistributing. Windows HEAD 5864035 clean, worker/dashboard running, fresh heartbeat, 2 completed jobs, inbox empty, only IRIS in data, SQLite quick_check ok. Direct isolated finite run, no registered worker kind, no package install/service restart/paid spending. Next: independent instrumented truth and labeled visibility; original randomized physical sessions and human baseline still needed. Do not repeat R10 as new evidence.


## R11 blind packet order leakage (2026-12-22 UTC)

See docs/r11_blind_order.md, scripts/r11_order_audit.py, tests/test_r11_blind_order.py and results/r11_blind_order/{before,after}.json. Found original blind_packet retained source manifest order despite opaque IDs. Synthetic class-blocked 20-item fixture, 100 packets per implementation: fixed first-half 0/second-half 1 rule 2000/2000 original versus 998/2000 (49.9%) after OS-random shuffle before copying; 1 vs 100 distinct label orders. All 4000 fixture copies hash-verified; 3/3 targeted Windows tests (new deterministic order/mapping test plus two existing blind tests). Code fcc2fa7, results ea46ff9; prediction fixed in script, synthetic truth sequences/digests saved. No independent blinding, physical trial, human result or evidence of actual IRIS exploitation. Public hashes/metadata and content cues still require review; old frozen packets unchanged. Installed HEAD 5864035 remains unchanged and still has old packet builder: use patched current code in an isolated checkout for future packets until reviewed deployment. Worker/dashboard running, SQLite quick_check ok (initial quoting failed then corrected), inbox empty, 2 completed jobs, data only IRIS. Direct isolated finite test; no registered queue kind, no package install, service restart or paid expense. Prokop/Gelens 2024 physical 0.43m pendulum derived trace candidate DOI 10.48804/SB7TNU CC BY-NC 4.0: public metadata API returned central login page; GitLab host DNS failure, no acquisition or bypass. MSU alternate DOI 10.17632/z4hvxjgtbz.2 catalog identified, not separate independent sessions. No new physical material. Next original randomized physical sessions, human comparison and independent instrumented truth; retain R04 tracker. Do not rerun spent IRIS/R10 or treat R11 as scientific confirmation.
