# R29 — cross-apparatus public dataset triage

**Date:** 2026-12-26 UTC  
**Purpose:** identify the next lawful, scientifically useful physical video/reference candidate after the R28 Mendeley API gate. This is a source-qualification decision, not an experiment.

## Fresh public-source findings

### Candidate A — Trifilar Pendulum, Mendeley Data v6
- DOI: 10.17632/zww548rfbn.6; published 2026-07-08; landing page declares CC BY 4.0.
- The public description reports recorded videos, processed measurement outputs and calibration results; objects have analytically known mass moments of inertia.
- Multiple configurations vary camera type, frame rate, camera distance and suspension configuration; repeated measurements are reported for each configuration.
- Fixed camera below a trifilar pendulum platform; printed n-fold edge markers; provided Python software extracts oscillation period and calculates MoI.
- The page does not expose a file inventory in the inspected HTML. It does not establish trial/session identifiers, number of independent rebuilds, per-file checksums, or which processed outputs are independent of the video algorithm.

**Fit:** strongest new candidate for a bounded RGB-only period/MoI reconstruction audit, because known analytical object inertia and repeated trials are described. It is not LV-P01 hidden-length confirmation and does not by itself establish independent sessions or a human comparison. The target is rotation/period/MoI, not translational point tracking. No files downloaded and no labels inspected.

### Candidate B — Energy Harvester, Mendeley Data v3
- DOI: 10.17632/y4cmrsdv9f.3; published 2024-10-07; landing page declares CC BY 4.0.
- Description reports 240 fps videos, synchronized acquisition, accelerometer and coil-voltage measurements, plus post-processed angular position/velocity/acceleration derived from video.
- The angular trajectories are explicitly post-processed from video, so they are not independent visual ground truth. Accelerometer/voltage streams may support timing and system-response checks, but they do not automatically provide independent angle labels.

**Fit:** secondary candidate for synchronization/energy-harvester dynamics, not primary visual-angle validation unless an independent angle reference is documented.

### Candidate C — Double Pendulum, Mendeley Data v2
- DOI: 10.17632/z4hvxjgtbz.2; published 2020-05-30; landing page declares CC BY 4.0.
- Description reports 1000 fps video with trackers and encoder data intended to validate video analysis.
- This is associated with the same Myers/Tempelman/Khasawneh research family already encountered in R10's 7yd2ntbh3w candidate. Do not count it as a new independent apparatus/session family without provenance comparison.
- A 6.77 GB video was reported in prior R10 source metadata for the related repository. Do not download large video blindly.

## Decision

Prioritize Candidate A for metadata-only file inventory and protocol qualification. It offers analytically known MoI and repeated trials across imaging configurations, but its suitability is conditional on obtaining:
1. an official complete file manifest with file sizes and checksums;
2. raw video for each selected trial and the exact corresponding independent reference/calibration file;
3. trial and session provenance, including whether repeats share one setup and calibration;
4. confirmation that the analytical MoI values were determined independently of the evaluated video-processing pipeline;
5. a small complete paired unit suitable for a bounded download.

If these conditions cannot be established through documented public metadata or legitimate access, stop; no browser-challenge bypass or bulk acquisition. Freeze RGB-only period/pose predictions before revealing calibration/reference values. Group all trials from one apparatus rebuild/session together. Compare with simple image geometry and the provided method, and report abstention and error by camera/configuration. Do not pool this benchmark into LV-P01.

## Owner installation audit

- DESKTOP-PUHG2PP reachable through authorized Alsalibi; Windows 11 health check succeeded.
- Existing scheduled tasks LiveVisionLab-worker and LiveVisionLab-dashboard both report Running.
- Read-only SQLite PRAGMA quick_check = ok; jobs table contains only two completed jobs (feature_extract and synthetic_smoke); no queued/running/failed/blocked work.
- state/inbox is empty; data root contains only iris/.
- Installed checkout remains clean at 5864035686e3efb0e8427bd5f100d6d058df0821. A fresh git fetch shows public main is 115 commits ahead and zero behind. The deployed installation was not updated.
- No worker job was enqueued: source triage is not a registered job kind. No service restart, package install, active-window interaction or local data mutation.

## Scientific status and accounting

No new physical sessions, frozen predictions, human observations or chance comparison. RBO July holdout remains unopened; the eight IRIS holdouts remain spent and unused. No candidate payload downloaded. No LV-P01 confirmation. Paid spending remains **US$0 / US$300**.
