# R27 — independent pendulum sensor/video source gate

**Date:** 2026-12-26 UTC  
**Decision:** Qualify as a candidate for visual angle/trajectory validation only; do not treat it as LV-P01 hidden-length confirmation and do not download payloads in this run.

## Source inspected

Amezquita, Montano, Bravo Zanoguera & Murrieta Rico, *Dataset of Inertial Sensor and Video Measurements for Pendulum Motion Validation*, Mendeley Data, version 1, DOI [10.17632/zn5mpn79v3.1](https://doi.org/10.17632/zn5mpn79v3.1), published 2026-01-30. The landing page declares CC BY 4.0.

The public description states:
- a single-plane, one-degree-of-freedom mechanical goniometer;
- two inertial sensors, one at the rotation origin and one at the distal end;
- the arm is fixed at zero degrees and released, producing oscillatory pendulum-like motion to approximately -90 degrees;
- synchronized Nikon Z50 optical video, 1920x1080 at 120 samples/s;
- two listed data groups: Data_100Hz_0908_R and Data_200Hz_0908_R.

## Scientific fit

**Useful:** independent sensor streams and synchronized video could support a cross-apparatus test of RGB-only angular/trajectory estimation, timing alignment, camera-to-sensor residuals, and failure/abstention under a real physical motion sequence.

**Not sufficient for LV-P01:** the described apparatus is a single goniometer configuration, not randomized concealed 20 cm / 40 cm free-pendulum trials. The public description does not establish independent session count, repeated apparatus rebuilds, randomized hidden lengths, matched visible equilibrium, blinded labels, or human responses. Two folder names must not be interpreted as two independent sessions; they may indicate sensor sampling-rate groups.

The dataset therefore cannot answer the primary hidden-length hypothesis or support a superhuman claim. At most it can qualify an optical angle tracker against inertial references on a different physical apparatus. IMU values are reference measurements, not perfect ground truth; sensor calibration, bias, alignment and timestamp semantics must be checked before scoring.

## Acquisition decision

The landing page exposes the two data-group names but the inspected public page did not expose per-file byte sizes or a machine-readable file manifest. No payload bytes were downloaded, no archive was extracted, and no data values or labels were opened. Do not guess file sizes or session independence. Before any acquisition, retrieve the official file manifest and sizes, pin DOI/version and checksums, confirm the CC BY attribution metadata, and choose the smallest complete paired video+sensor unit. Do not bypass browser challenges or access controls.

## Preregistered use if acquired

1. Keep this dataset in a separate cross-apparatus tracker qualification, never merge it into LV-P01 trial counts.
2. Select a development recording using metadata only; hold out any other independently documented recording/session before viewing sensor values.
3. Freeze RGB-only angle/point predictions and their hashes before joining IMU reference streams.
4. Align clocks only with documented independent synchronization anchors; estimate on one anchor subset and evaluate residuals on separate anchors. If anchors are absent or semantics ambiguous, report alignment as unverified and do not score.
5. Report angular error, visible-point error, visibility/abstention, drift and latency separately. Compare against a simple image-geometry baseline and an IMU-only baseline; no human comparison is implied.
6. If only one recording/session exists, results remain a single-apparatus case study, not independent-session generalization.

## Owner installation audit (2026-12-26)

Authorized Alsalibi check:
- DESKTOP-PUHG2PP online; installed worktree clean at 5864035686e3efb0e8427bd5f100d6d058df0821.
- Both scheduled tasks report Running. Process inspection shows dashboard and worker command lines under the existing project; worker runtime row is waiting, active_job=null, heartbeat 2026-12-26T07:16:31.913+00:00.
- SQLite read-only PRAGMA quick_check returned ok; CLI status: 0 queued, 0 running, 2 completed, 0 failed, 0 blocked.
- Inbox empty; data/ contains only iris/.
- No job was enqueued, no service restarted, no package installed, no foreground window touched.

The deployed branch is behind the current public main. A GitHub compare from installed SHA 5864035686e3efb0e8427bd5f100d6d058df0821 to public SHA d1c3db1efa786332112d24c736ca730c1b064632 reports 106 commits ahead and zero behind. Do not pull this large research-history delta into the running installation automatically; reconcile and test it separately.

## Outcome

No new physical sessions, predictions, human observations, chance comparison, or LV-P01 confirmatory evidence. RBO July holdout remains unopened; the eight IRIS holdouts remain spent and unused. Paid spending remains US$0 / US$300. The next primary requirement is still owner-recorded randomized pendulum sessions with separate answer custody and blinded human responses.
