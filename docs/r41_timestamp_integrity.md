# R41 — presentation-timestamp integrity preflight

Date: 2026-12-29 UTC. Isolated tooling qualification; no source media was opened.

## Why this step

R40 correctly recorded that its manifest utility does not inspect containers or decoded frame timing. A nominal FPS field is not enough to establish the actual presentation-time sequence. A shuffled-frame control can be compromised if irregular timestamps, duplicated PTS, missing PTS or large gaps are silently treated as a regular cadence.

## Implementation

Added `scripts/timestamp_audit.py`, a read-only parser for FFprobe JSON generated with decoded frame records. It uses integer best-effort PTS multiplied by the stream time_base (rational arithmetic), rejects missing/duplicate/non-monotonic timestamps, estimates median interval and measured median FPS, flags non-uniform intervals and large gaps, and compares the median-PTS rate with avg_frame_rate.

This is a preflight diagnostic, not a frame repair or resampling tool. It does not modify video, infer exposure timing, prove camera-clock accuracy, or distinguish VFR from packet loss/timestamp corruption when only an isolated irregular interval is present. A flagged file must be reviewed or excluded under a rule frozen before inference; never silently normalize it.

## Tests and retained failure

Ten synthetic unit tests passed on the existing project Python in an isolated `%TEMP%\lv_r41` directory. The first test run exposed a real detector flaw: median absolute deviation alone missed a single large interval because the median deviation remained zero. The implementation now also checks maximum relative interval deviation. A second run failed only because the test expected the old output label; the expectation was corrected. Final result: 10/10 PASS.

No actual source video, IRIS clip, held-out item, answer label, model, or human response was read. The fixture establishes parser behavior only; it is not evidence that any project video is CFR or VFR.

## Current host audit

Authorized Alsalibi confirms DESKTOP-PUHG2PP online. Existing checkout remains clean at `5864035686e3efb0e8427bd5f100d6d058df0821`; cached origin/main `9266a93eecf98a0798d9279f0ee0b34c138e87ce`, 154 commits ahead, zero local commits ahead. SQLite read-only `quick_check=ok`; schema tables include jobs/checkpoints/events/hypotheses/datasets/runtime/reports/ledger. Jobs: exactly two, both completed; reports=13, hypotheses=3, datasets=1, ledger=0; inbox empty. Runtime: worker_state=waiting, active_job=null, PID 22288, heartbeat 2026-12-29T19:16:03Z. Both scheduled tasks report Running. FFprobe and FFmpeg are discoverable. No service restart, database write, queue mutation, package install, or local project deployment.

A first PowerShell-style terminal command failed because the remote terminal is cmd-oriented. A first SQLite query used a nonexistent `status` column; schema inspection established the correct column is `state`. These diagnostic failures are retained; no data was changed.

## Interpretation and next gate

Do not apply this utility to exposed IRIS R01 holdouts or open RBO July holdout. The next development/confirmatory physical material must be new, independently randomized sessions with separate ground-truth custody. Before making any temporal derivative, run the PTS audit on authorized new source files, freeze all exclusion rules, then create the R40 ordered/final/shuffled manifests. All derivatives remain one trial/session unit.

No new physical sessions, frozen predictions, human/chance comparison or confirmatory result. Paid spend remains US$0 / US$300.
