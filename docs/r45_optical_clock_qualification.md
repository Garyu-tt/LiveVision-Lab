# R45 — independent optical time-reference qualification design

Date: 2026-12-30 UTC
Status: design-only; no calibration recording acquired or analyzed.

## Motivation and new literature

R44 correctly separates nominal FPS, container PTS, and sensor capture timing. This cycle adds a concrete independent-reference design.

- Meyer et al., *RocSync: Millisecond-Accurate Temporal Synchronization for Heterogeneous Camera Systems*, Sensors 26(3), 1036, published 2026-02-05, https://doi.org/10.3390/s26031036. The paper encodes time in a visible/IR LED clock and estimates exposure windows; it reports 1.34 ms RMSE against hardware synchronization in its evaluated setup. It also discusses rolling-shutter-dependent exposure timing and notes that post-hoc frame matching cannot eliminate shutter phase uncertainty.
- Wach, *Determining Video Frame Capture Rate through Reverse Engineering*, SAE 2026-01-0543, published 2026-04-07, https://doi.org/10.4271/2026-01-0543. The method records a calibrated LED lightboard, compares displayed reference time with PTS, and investigates frame skips, rate changes and rolling shutter.
- Molnar et al., *Accuracy of Timestamps in Digital and Network Video Recorders*, SAE 2025-01-8690, presented 2025-04-01, https://doi.org/10.4271/2025-01-8690. Across 54 recordings, displayed timestamp seconds were not always accurate second-to-second; reported mean error was 2.99 ms and maximum per-second error 22 ms in the tested configurations.
- SWGDE, *Best Practices for Frame Timing Analysis of Video Stored in ISO Base Media File Formats*, v1.1, 2022-06-09, https://www.swgde.org/wp-content/uploads/2023/11/2022-06-09-SWGDE-Best-Practices-for-Frame-Timing-Analysis-of-Video-Stored-in-ISO-Base-Media-File-Formats_v1.1.pdf. Recommends calibrated external timing references, sufficient duration, measurements at multiple file positions and consideration of rolling shutter.

These are methodological precedents, not LV-P01 measurements or guarantees for a consumer phone.

## R45 decision

Do not claim camera timing is qualified from nominal FPS or PTS alone. Before any confirmatory LV-P01 acquisition, make one independent qualification recording using a calibrated, periodic optical reference visible in the same camera field.

A low-cost implementation may use a microcontroller-driven LED pulse train only if its oscillator/frequency has a traceable calibration or is checked against a calibrated frequency counter. An uncalibrated phone animation, screen refresh, software timer, or mains flicker is not an adequate reference. No new hardware purchase is authorized by this design; use existing equipment only if its timing specification can be independently verified.

## Proposed qualification recording

1. Lock the exact camera mode, resolution, exposure, focus, stabilization and recording application intended for LV-P01. Record device/model, firmware, app version and all settings.
2. Place the optical reference in the same plane and near the pendulum image region. Keep it visible throughout a qualification clip longer than the planned 8-second trial; include a repeated start/end calibration segment to expose drift.
3. Preserve original camera files, sidecar metadata and unmodified PTS. Hash source files before decoding.
4. Decode frames without constant-frame-rate conversion. For every decoded frame, record frame index, integer PTS, time_base, packet duration if available, duplicate-image run, decode status and reference state.
5. Estimate reference phase/time independently from the LED code. Retain the reference's stated calibration uncertainty and exposure-window ambiguity. Do not equate LED transition time with exposure midpoint without a shutter model.
6. Fit an affine mapping from media time to reference time, t_ref = a + b*t_media, on the first calibration segment only. Evaluate residuals and drift on the final segment; do not refit on the evaluation segment. Report offset, rate error, residual distribution, maximum absolute residual and uncertainty.
7. For rolling-shutter cameras, repeat the calibration with the reference at the top, center and bottom of the image, or use a reference whose geometry permits estimating row-dependent exposure. Report the worst supported region; do not silently average away row timing.
8. Compare decoded pixel hashes/perceptual duplicates with optical-state progression. A repeated decoded frame is not automatically a sensor duplicate; codec repeat pictures and identical static content must be distinguished from reference progression.
9. Preserve every failed/ambiguous calibration. A missing or unreadable reference means timing status UNKNOWN, not PASS.

## Predeclared qualification outputs

The calibration report must contain:
- source SHA-256 and immutable acquisition metadata;
- nominal FPS, stream time_base, PTS interval quantiles and gap/duplicate counts;
- optical reference frequency, calibration source, uncertainty and decoding method;
- fitted offset and rate/drift with uncertainty;
- independent end-segment residuals and maximum absolute error;
- rolling-shutter/row-position assessment;
- explicit PASS / FAIL / UNKNOWN plus reason.

No numerical pass threshold is invented in R45. It must be derived before acquisition from the temporal precision needed by the frozen LV-P01 estimator and the uncertainty budget for period estimation, then frozen in a versioned calibration specification. If no traceable optical reference is available, retain the status UNKNOWN and do not claim camera-clock qualification.

## Leakage and independence controls

The calibration reference is metrology metadata, not a class label. It must not encode pendulum length, trial order, session identity or any hidden answer. Qualification footage is not an LV-P01 scored trial. All derived FPS/codec variants remain paired derivatives of one source recording. Do not open IRIS holdout answers or the unopened RBO holdout to develop this calibration procedure.

## Scope

This is a literature-based protocol design. No physical apparatus was assembled, no camera recording or calibration reference was acquired, no model inference was run, no frozen prediction was created, and no physical evidence or human response was added. No packages were installed and no paid expense was incurred. LV-P01's draft 720p/30-fps setting, sample counts, endpoints and thresholds remain unchanged.
