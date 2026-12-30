# R44 — temporal sampling is not the same as capture-clock validation

Date: 2026-12-30 UTC

## Trigger and sources

Reviewed:
- Echiburu Fuenzalida & Fernández Astudillo, *Does a Higher Frame Rate Improve the Measurement of g? Precision and Accuracy in Video Analysis*, arXiv:2609.16243, submitted 2026-09-11 / public 2026-09-14: https://arxiv.org/abs/2609.16243
- Teeple et al., *Pendulum-based method for determining the temporal accuracy of digital video-based motion capture systems*, Gait & Posture (2009), DOI: https://doi.org/10.1016/j.gaitpost.2008.09.008

## Findings

The 2026 study started from 120 fps recordings and generated 60/30/10 fps series by uniform temporal decimation while preserving original timestamps. For its eight pendulum realisations, the fitted mean g estimates were 9.9257, 9.9251, 9.9248 and 9.9247 m/s² at 120, 60, 30 and 10 fps; standard deviations were 0.0348, 0.0348, 0.0349 and 0.0368 m/s². Its 12-phase 10-fps sensitivity analysis found phase variation smaller than between-realisation variation. This is encouraging for period fitting on a repeated oscillator, but is a small study (eight pendulum realisations), uses one 0.50 m apparatus and a global damped-sinusoid fit, and does not establish that 10 fps is adequate for LV-P01's visual detection, hidden-length classification, or nuisance conditions.

The 2009 camera-system study used a pendulum as a temporal reference and found nominal frame rates close to 29.97 fps while some systems still exhibited frame-duplication artefacts. Reported RMS discrepancies were 3–5% for angular position and 5–15% for angular speed. The practical implication is that nominal FPS and decoded presentation timestamps are not equivalent to verified exposure/capture timing.

## R44 decision

1. Keep LV-P01's draft 720p/30-fps acquisition setting unchanged. Do not increase capture FPS solely on the assumption that more frames always improve period accuracy.
2. Keep R41's PTS audit as a container/decoder integrity screen only. A passing PTS audit does not certify sensor exposure cadence, duplicate sensor frames, rolling-shutter timing, or camera-clock accuracy.
3. Before any confirmatory acquisition, qualify the actual camera mode using an independent temporal reference visible in the recording (for example, a calibrated pulsed optical reference with documented frequency and uncertainty), or an independently validated camera timing record. Preserve raw timestamps and report both nominal and measured rates.
4. Any downsampled 15/10-fps derivative remains a paired diagnostic from the same source trial/session. Never count it as a new physical trial. Preserve source timestamps and select frames by time, not by relabelling a lower-rate sequence as if it were captured natively.
5. The first timing qualification should report: duplicate-image runs, PTS intervals, independently measured pulse intervals, drift across the clip, dropped/duplicated frame evidence, and uncertainty. If the external reference is absent or invalid, mark timing calibration unknown rather than infer it from nominal FPS.
6. No FPS/codec threshold or confirmatory endpoint is changed in this cycle. Any revised acquisition protocol must be versioned and frozen before new control sessions are recorded.

## Scope and limitations

This is a literature-based metrology design audit. No source video, answer label, held-out item, prediction, human response, or physical recording was accessed. No model was run and no physical evidence was added. The cited 2026 study's eight pendulum realisations and the 2009 camera-system findings are external evidence, not LiveVision Lab results.

## Authorized host checkpoint

DESKTOP-PUHG2PP is online (Windows 11). Installed project at %USERPROFILE%\Documents\LiveVision-Lab:
- installed HEAD: 5864035686e3efb0e8427bd5f100d6d058df0821
- fetched origin/main: e2e170a22263bd172eab0e2e98d234bd51da5a98
- 178 commits behind, zero commits ahead; working tree clean.
- LiveVisionLab-worker and LiveVisionLab-dashboard scheduled tasks both Running; LastTaskResult 267009 observed while Running.
- SQLite opened read-only; PRAGMA quick_check=ok; tables include jobs/checkpoints/events/hypotheses/datasets/runtime/reports/ledger.
- Exactly two jobs, both completed; runtime worker_state=waiting, active_job=null, PID 22288, heartbeat 2026-12-30T13:15:58.282Z.
- state/inbox empty; data root contains only iris/.
- A first audit command used PowerShell syntax in the cmd-oriented terminal and exited 255 without changing state; corrected cmd-compatible inspection succeeded. A subsequent git fetch updated only remote-tracking refs, not the working tree.

No queue mutation, service restart, package install, deployment update, active-window interaction, physical acquisition, prediction, human/chance comparison, or GPU inference. IRIS R01's eight holdouts remain spent and unused; RBO July holdout remains unopened. Paid spending US$0 / US$300.
