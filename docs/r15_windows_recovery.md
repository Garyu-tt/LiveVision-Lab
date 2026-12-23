# R15 — native Windows interruption regression and paired-source catalog

2026-12-23 UTC. Engineering qualification and acquisition checkpoint only.

## Recovery

R12's failing Windows assertion assumed that subprocess SIGTERM invokes the Python handler and exits zero. On Windows, subprocess SIGTERM is implemented as TerminateProcess, not graceful POSIX signaling. Preserve the graceful test on POSIX, explicitly skip only that path on Windows, and add an actual abrupt-process-death regression on both platforms. No runtime source changes.

Hypothesis: after abrupt death the job remains running with a lease; normal lease expiration permits recovery of the same job with no changed committed checkpoint and no duplicate result. The finite fixture uses 45 synthetic trials, a 30 ms artificial delay, a 2 s lease, interruption after at least three durable trials, and an isolated temporary database. The test asserts the interrupted state, nonzero process exit, waits for expiry without changing SQLite, then checks attempt count 2, all 45 trial checkpoints, preservation of every checkpoint observed after interruption and exactly one result. The POSIX path instead requires zero exit and queued state.

Native Windows full suite, repeated twice after patch: 40 discovered, 39 pass, 1 explicit POSIX-only skip, 0 failed (final run 5.109 s). See results/r15_recovery/windows_unittest.txt. The earlier uncorrected 38/39 result is retained in R12; this is not a claim that the POSIX path was tested on Windows. The new Windows crash regression is not a real reboot, power-loss, NTFS durability or live scheduled-task interruption test. Initial command-length and file line-ending errors were corrected before final testing. Test-only change; production worker, dashboard, SQLite and installed HEAD 5864035 untouched.

## New paired source

Amezquita, Montano, Bravo Zanoguera, Murrieta Rico (2026-01-30), DOI 10.17632/zn5mpn79v3.1, CC BY 4.0. Public dataset metadata API returned 42 files, not an empty dataset: 21 CSV and 21 MP4 filenames with matching numeric IDs and same folder IDs, 39,551,578 CSV bytes plus 770,723,409 video bytes, total 810,274,987. Source catalog includes publisher SHA-256 and public download links for all 42. Matching IDs establish candidate pairs only; timing alignment, semantics, independent sessions, measurement uncertainty and true raw-video status remain unverified. First CSV download returned browser challenge; no verified file downloaded. Do not circumvent the challenge. Root folder listing alone misleadingly returned empty. No model predictions or physical scores generated.

Next: acquire through ordinary permitted download path, exclude first schema-development pair, freeze timestamp alignment and visual-only tracking before any held-back sensor comparison. Treat the two folder groups as possible conditions, not established independent sessions. Sensor is a comparison instrument, not unquestionable ground truth. This apparatus is not the randomized hidden-length LV-P01 protocol. Keep R02/R04 unchanged and obtain human observations on independently collected randomized sessions before H2.

## Live state

Owner host reachable, installed tree clean at 5864035, both scheduled tasks running, worker waiting with recent heartbeat (07:19:20 UTC), SQLite read-only quick_check ok, two completed jobs, no active job, inbox empty, data only IRIS. Direct isolated test run with existing venv; no paid expense, package installation, service restart or live queue change. No external model requests. No new scientific confirmation.
