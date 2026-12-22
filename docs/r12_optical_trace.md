# R12 — external optical-angle trace transfer (exploratory)
Frozen protocol before acquisition of evaluation traces, 2026-12-22.

Hypothesis: R02-v1, unchanged, can recover nominal pendulum length class from six seconds of real optically derived angular motion, beyond a synthetic generator. This is a trajectory transfer test, not LV-P01 confirmation or independent instrument truth.

Source: Marco Polo Moreno de Souza, "Pendulum Tracker – SimuFísica application data", Zenodo, 2025-06-01, https://doi.org/10.5281/zenodo.15569631. Zenodo public API metadata reports CC BY 4.0. The source app uses camera tracking. The text files report time in seconds and angle in degrees. Only 37.3 cm room/sphere TXT inspected to establish parser schema, excluded from evaluation along with CSV variants. Select all 11 other room/sphere TXT files listed in frozen acquisition script, including both 63.3 variants. No extrapolation to independent physical sessions; same apparatus/source, possible related repeats. Nominal length from filename, no independently verified measurement. Labels are public; acquisition agent has seen file names. No independent blinding. Do not treat these as matched 20/40 cm randomized LV-P01 trials.

Use SHA-256 verified opaque local filenames, first six seconds of recorded samples (no cherry-picking or resampling), angle as displacement proxy, R02-v1 parameters unchanged including 30 cm boundary, 0.6–1.6 Hz grid and abstention rules. No fitting/tuning on the eleven traces. Save all parse/integrity errors as abstentions. Freeze predictions in repository before running score; publish all outcomes, nominal lengths, accepted length errors, coverage, full denominator accuracy, class-balanced accuracy, 50% uniform baseline and majority baseline. No iid significance. No raw media, private local paths, or human data published. Future calibration must use fresh data. No paid spending, packages, casino or external LLM.

Initial Windows full regression on ec9a2ca: 38/39 pass; subprocess interruption test assumes POSIX SIGTERM exit 0/queued, but native Windows returns 1 (forced termination). This is a test portability issue candidate, not established queue regression. Preserve failure and investigate platform-specific lease recovery separately. Current installed worker untouched.

## Executed result

All 11 planned evaluation traces (558,612 bytes) acquired and matched the official MD5 metadata; SHA-256 verified at prediction time. The 37.3 cm development file was checked separately (MD5 2a47a5cdab92a83d9024b2fbbfa6fefa) and not scored. Initial parallel download and subsequent sequential downloads encountered network read timeouts; preserved verified files and resumed only missing ones via publicly advertised Zenodo API content links. No access-control bypass. Frozen protocol/adapter 7267ec3, acquisition recovery d96fb34 and c2a389c, prediction commit 94f576c before score commit 8d61f63. Predictions file SHA-256 ebb8fa0d43f0bf8c6f4405bfef29dfe0e57c77dfdecdfdef53326b294a50f1ed; prediction row digest f649d86096f5e6cb716c383ff83600fe48e9885a46f8ef2f157b86eb17206ea0. Score file SHA-256 fbc36d13892e69821e2329b6660af9c9bf02c72431510f9cf6e4d40ff843823f.

| Endpoint | Value |
| --- | ---: |
| Correct on all trials (abstentions not correct) | 10/11 (90.91%) |
| Incorrect / abstained | 0 / 1 |
| Short class | 1/2 correct, 1 abstention |
| Long class | 9/9 correct |
| Class-balanced all-trial accuracy | 75% |
| Constant majority baseline | 9/11 (81.82%); 50% balanced |
| Uniform expected accuracy | 50% |
| Median absolute length difference, accepted estimates | 3.135 mm |

The 28.8 cm trace was estimated at 29.042 cm but abstained under the unchanged cross-class score-gap rule (0.01872 < 0.15); no threshold tuning. The largest accepted absolute length difference was 11.08 mm on the 61.5 cm trace. The 69 cm trace hit the lowest frequency grid endpoint (0.6 Hz), so the small error there cannot establish reliable extrapolation. These are differences from nominal filenames, not calibrated measurement uncertainty. One author/source/apparatus family, unknown session independence, possible related repeats, imbalance, public labels known to acquisition operator, optical angle traces (already processed), no raw video, no human or sensor comparison; no H1/H2 result. Do not treat 10/10 accepted as overall accuracy or reuse these traces as fresh confirmation.

## Operations

Owner endpoint reachable; installed HEAD 5864035 clean, scheduled worker/dashboard Running, 2 completed jobs, no queued/running/failed/blocked, inbox empty, data only IRIS. SQLite CLI check initially failed due URI parsing, ordinary path quick_check returned ok. Direct isolated finite NumPy run in R12 worktree; not a registered job kind, no services restarted, installation untouched, no packages or paid spending. Full current Windows suite before new code: 38/39; test_actual_worker_terminates_and_resumes_saved_trials expects POSIX graceful SIGTERM exit 0 but Windows returned 1; retain failure, qualify native lease-expiration path before claiming full regression green. No changes to test or runtime in R12.

New candidate: Amezquita et al., 2026-01-30, https://doi.org/10.17632/zn5mpn79v3.1, CC BY 4.0 catalog, synchronized two IMUs and 120 fps optical capture; actual files and independent reference not yet qualified. Next priority sensor/video comparison or original randomized matched sessions and human baseline. R04 unchanged.
