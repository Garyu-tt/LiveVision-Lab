# R30 — Trifilar independent-reference and uncertainty gate

**Date:** 2026-12-27 UTC. This is a source/method qualification, not a physical experiment.

## Fresh source evidence
The current [Mendeley Data v6 page](https://data.mendeley.com/datasets/zww548rfbn/6), published 2026-07-08 under CC BY 4.0, describes video, calibration/processed outputs and analytically known object moments of inertia. The visible page inventory does not expose a complete trial-level video/reference manifest, session identifiers or checksums.

The associated [open-access paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13594614/) describes a trifilar setup and its assumptions: rigid platform, equal-length effectively inextensible suspension lines, symmetric geometry, small-angle approximation, negligible friction and aerodynamic damping. It recommends 20–30 s recordings and at least ten oscillations.

The companion [software repository](https://github.com/UCD-Space-Research/Trifilar-Pendulum-MoI-Measurement) tracks central N=5 and outer N=4 printed markers from video and calculates period/MoI. Its self-test values are an implementation check, not independent ground truth for another tracker. Any period/MoI output produced by the same video/tracking chain is excluded as reference.

## Independent-reference equations
For small-angle trifilar motion:
I_video = M*g*r^2*T_video^2 / (4*pi^2*L)
and an independently derived analytical MoI implies:
T_analytic = 2*pi*sqrt(I_analytic*L/(M*g*r^2)).
Here M is total oscillating mass, r suspension radius, L effective suspension length. Compare RGB-only T_video against T_analytic derived from independent CAD/mass geometry. I_analytic is eligible only if it was not calculated from this video, its tracker, or fitted video period. Document platform/object decomposition and any parallel-axis correction.

## Frozen evaluation contract
1. Predictor receives RGB and non-label nuisance metadata only. Exclude filenames/folder names, timestamps that encode trial order, output CSVs, tracker plots, analytical MoI, mass labels encoding object identity, and reference mappings.
2. Before opening references, commit per-video period, uncertainty, coverage/abstention, and hashes of video, code, configuration and predictions.
3. Group all trials sharing physical rebuild, marker placement, calibration or acquisition session into one cluster. Camera/FPS/distance variants of the same trial are paired nuisance conditions, not independent sessions.
4. After freeze, score against independent CAD/geometry MoI and implied period. Report period error, relative MoI error, interval coverage, abstention and camera/configuration strata. Cluster uncertainty by session, never by frames/cycles.
5. Baselines: development median period; source tracker as comparator only; evaluator-only analytic reference. Include shuffled-video/reference and within-session label permutation controls.
6. Verify small-angle validity, damping window, minimum cycles, FPS/timebase, suspension geometry, mass and CoM offset. Otherwise mark non-scoreable.
7. Keep this benchmark separate from LV-P01 hidden-length confirmation; it does not provide randomized concealed lengths, independent custody or human observers.

## Uncertainty
For independent relative standard uncertainties:
u(I_video)/I_video = sqrt((uM/M)^2 + (2ur/r)^2 + (2uT/T)^2 + (uL/L)^2).
This assumes independent inputs. If covariance is unknown, also report a conservative linear sensitivity bound. The analytic-period uncertainty additionally includes uncertainty in I_analytic. The accompanying script implements the equations; its tests use synthetic arithmetic only.

## Acquisition decision
No dataset payload acquired and no labels opened. Do not download the full archive or run the authors' tracker yet. Continue only after a legitimate complete manifest identifies raw RGB paired with independently derived CAD/geometry reference, exact masses/geometry, and session provenance. Otherwise close this source as a methods/design reference, not a benchmark.

## Owner installation
DESKTOP-PUHG2PP reachable through authorized Alsalibi. Worker/dashboard scheduled tasks Running. Read-only SQLite quick_check=ok; jobs table contains exactly two completed rows. Inbox empty; data root only iris/. A first audit query used the wrong jobs column (status); schema inspection showed state, and the corrected query confirmed the two completed jobs. No services restarted, packages installed, jobs enqueued, or active windows touched.

Fresh fetch shows public main 118 commits ahead and zero behind the installed checkout. Installed checkout remains unchanged; do not bulk-pull into the running deployment.

## Scientific status
No new physical sessions, frozen physical predictions, human observations, chance comparison or LV-P01 confirmation. IRIS eight holdouts remain spent and unused; RBO July holdout remains unopened. Paid spending: US$0 / US$300.
