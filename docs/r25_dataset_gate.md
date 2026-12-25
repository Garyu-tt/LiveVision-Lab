# R25 — external point-tracking dataset gate (2026-12-25 UTC)

## Decision

Do not tune another contour detector against the already-spent June laptop07 sequence. The installed owner project has no RBO material in its `data/` directory, and the July RBO holdout must remain sealed. Instead, qualify an external, independently annotated point-tracking source for a separate visibility/reacquisition engineering track. This is not a substitute for LV-P01 hidden-state confirmation.

## Current candidates

### RoboMoCap — high scientific potential, acquisition deferred

The official BitRobot dataset card reports CC BY 4.0, more than 200 hours, 14 participants, 290+ actions and 5.21 TB. It pairs six head cameras, two wrist cameras, external video, 120 Hz 53-marker optical motion capture, object-marker motion and object geometry. The public file tree exposes separate `actions/`, `calibration/`, `metadata/`, and `objects/` areas; its published validation/test split is participant-held-out.

This is the strongest candidate for a future cross-participant visual-to-instrumented-motion audit, but not a direct replacement for the hidden-length pendulum experiment. The full dataset is impractical to mirror on the current owner machine. A future acquisition must select a small number of permitted sessions from metadata first, verify exact video/object/mocap synchronization and source license, and retain participant-level split integrity. No RoboMoCap bytes were downloaded in this run.

Sources: https://huggingface.co/datasets/BitRobot/robomocap ; https://bitrobot-foundation.github.io/robomocap/ ; paper https://arxiv.org/abs/2611.10994 .

### TAP-Vid / RoboTAP — useful for visibility and point identity, not physical-state labels

The official TAP-Vid documentation describes 30 DAVIS validation videos with human-annotated point tracks and occlusion labels. Its reader/evaluator supports single-point queries; the documentation explicitly warns that predictions for one query must not depend on other queries in the same batch, because other query points may leak grouping/motion information. The annotations are CC BY, but DAVIS source videos retain creator-specific licenses, so no bulk acquisition or redistribution is approved by this gate.

The official TAP repository describes RoboTAP as 265 real robotics videos with manual point annotations and says the RoboTAP videos/annotations are CC BY. It is a better immediate candidate for visibility/reacquisition software qualification than DAVIS, but it does not supply independent instrumented physical truth for the LV-P01 hidden-state question. It is an evaluation-only benchmark; avoid training or threshold tuning on its evaluation annotations before a frozen run.

Sources: https://tapvid.github.io/ ; https://github.com/google-deepmind/tapnet/tree/main/tapnet/tapvid ; https://github.com/google-deepmind/tapnet .

## Frozen selection rules

1. Keep RBO July 2017 candidate group sealed; no labels or pixels from it were read in this run.
2. Keep the 8 IRIS holdouts spent and class/camera-confounded; no re-analysis.
3. For any TAP/RoboTAP test, query one point at a time; no cross-query context. Keep videos grouped by source video and any available source/session identity.
4. Report point accuracy, visibility precision/recall, occlusion recovery delay, wrong-identity reacquisition, and abstention/coverage separately. A correct point coordinate with the wrong identity is an error.
5. Treat TAP/RoboTAP as a tracker/visibility engineering benchmark only. No claim about hidden physical properties, independent apparatus generalization, or human superiority.
6. RoboMoCap acquisition requires a bounded sample manifest, exact source-specific license review, synchronization validation and a participant-held-out split before opening any labels.

## Owner installation audit

On 2026-12-25, Alsalibi health confirmed DESKTOP-PUHG2PP online. The existing installation at `%USERPROFILE%\\Documents\\LiveVision-Lab` is clean at local HEAD `5864035686e3efb0e8427bd5f100d6d058df0821`; its `data/` directory contains only `iris/`, not the RBO June packet or any new external dataset. `LiveVisionLab-worker` and `LiveVisionLab-dashboard` scheduled tasks are Running. SQLite `PRAGMA quick_check` returned `ok`; schema tables are present; inbox is empty. Runtime says worker state `waiting`, no active job, heartbeat `2026-12-25T19:16:13.930+00:00`. Existing completed jobs remain the IRIS feature replay and synthetic Windows recovery qualification. No new job was submitted: the registered worker does not have a dataset-license/source-audit job kind, and no new media were acquired. Working tree is clean. No services were restarted, no packages installed, and no foreground window was touched.

The local installation remains intentionally pinned to its deployed HEAD; newer research commits in the public repository are not silently pulled into the running services.

## Evidence status

- New public source review: completed.
- New dataset bytes acquired and hash-verified: none.
- New physical sessions: none.
- New frozen model predictions: none.
- Human comparison / chance comparison on new physical trials: none.
- Paid spending: US$0 of US$300.
- Scientific conclusion: no change. LV-P01 confirmation remains blocked on owner-recorded randomized physical sessions, an independent answer custodian and human responses.
