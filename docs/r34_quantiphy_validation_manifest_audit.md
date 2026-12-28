# R34 — QuantiPhy validation manifest and independence audit

Date: 2026-12-28 UTC. Public metadata/CSV structure audit only. No video payload downloaded and no model inference or predictions.

## Finding: the 158/159 discrepancy is a version/indexing issue

The official Hugging Face validation repository exposes a pinned CSV at revision `9fd2487c163b4cdb25984a98f6ae7754d3c40f65`. The pinned file page identifies `validation_dataset.csv` (44.1 kB); the current dataset viewer reports **158 validation rows**. A search-index result still reports 159 rows. The R34 working count is therefore 158 for the pinned CSV/viewer; the 159 figure is treated as stale or version-skewed index output, not silently averaged. Re-audit the pinned file if the repository revision changes.

The viewer reports 24 distinct `video_id` values. Thus 158 QA rows are not 158 independent observations. The inferential unit is the source video, and physical-session clustering may be coarser still.

## Data handling and exposure

The public validation CSV visibly includes `ground_truth_posterior`. During this audit the CSV rows and answer values were visible in the public file viewer. They were not used for model selection, prompt tuning, threshold selection, or predictions. Nevertheless, the validation labels are now considered **exposed to this research process** and must not be presented as a fresh blind confirmatory set. Any later exploratory run must be explicitly labelled exposed/development-only. Do not copy the labels into LiveVision-Lab or publish them.

The CSV contains a legacy question identifier as its first unnamed/index column and numerous empty trailing columns in the rendered view. The official evaluation README also documents video_id/question/parsed_value fields, while a repository discussion reports a question_id mismatch between CSV and Parquet. Preserve the pinned CSV revision and do not assume Parquet row ordering is a stable join key. Join by explicit stable identifiers only after inspecting the actual schemas.

## Source and license gate

The validation dataset card labels the metadata package CC-BY-4.0, but its README says source videos retain their original licenses. The CSV's `video_source` field identifies broad provenance classes; it does not by itself establish recording-session independence, instrument calibration, or redistribution permission for each clip. No video was downloaded, and no per-video source license or lab session lineage was qualified.

## Decision

QuantiPhy remains an adjacent quantitative-video benchmark for method comparison only. The validation set is now exposed and development-only for this project. The official test labels remain withheld and were not accessed. No leaderboard submission is possible through the expired competition workflow. This does not change LV-P01's requirement for new owner-authorized randomized physical sessions, sequestered truth, frozen predictions, chance baselines, and blinded human responses.

## Reproducible audit helper

`scripts/r34_quantiphy_manifest_audit.py` reports row counts, source/type counts, unique video IDs, per-video clustering, duplicate video-question keys, and missing columns. It intentionally never emits ground-truth values. Synthetic unit tests are in `tests/test_r34_quantiphy_manifest_audit.py`.

## Host / operations

Authorized Alsalibi health check reported DESKTOP-PUHG2PP online with Windows 11 interactive session. A first terminal audit command failed due shell quoting; a corrected PowerShell command then confirmed installed HEAD `5864035686e3efb0e8427bd5f100d6d058df0821`, clean working tree, SQLite read-only `PRAGMA quick_check=ok`, exactly two completed jobs and no other states, empty `state/inbox`, and both scheduled tasks Running. Their Task Scheduler LastTaskResult remains `267009` despite Running state; not interpreted as a fresh failure and no restart was attempted. No project deployment changes, job enqueue, package install, active-window interaction, dataset download, or paid expense.

IRIS eight held-out clips remain spent and unused; RBO July holdout remains unopened. No new physical sessions, frozen physical predictions, human comparison, or chance comparison. Spend US$0 / US$300.
