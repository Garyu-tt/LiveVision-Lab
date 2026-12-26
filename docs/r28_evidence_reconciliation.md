# R28 — evidence hierarchy and synchronized-source access gate

**Date:** 2026-12-26 UTC  
**Purpose:** reconcile the R10–R16 physical-transfer results with the R27 synchronized video/IMU candidate, and verify whether the official Mendeley API exposes a usable manifest without credentials.

## Fresh repository and owner-host audit

- GitHub default branch `main`: `b2b042765447af0a2500d67067eff1d393cb0b41`.
- Compare from installed owner-host commit `5864035686e3efb0e8427bd5f100d6d058df0821`: **109 commits ahead, 0 behind**. The Windows checkout reports `main...origin/main [behind 69]`; that local remote-tracking ref is stale relative to live GitHub. Do not pull or reset the running installation.
- DESKTOP-PUHG2PP is online (Windows 11; interactive desktop available).
- Existing worker/dashboard scheduled tasks both report Running. SQLite read-only `PRAGMA quick_check` = `ok`; schema is intact. Two jobs total, both completed; no queued/running/failed/blocked jobs. Runtime says worker_state=waiting, active_job=null, heartbeat `2026-12-26T13:16:44.621+00:00`. Inbox empty. No service restart, package install, deployment or new job.
- The first diagnostic query assumed a `jobs.status` column; actual schema uses `jobs.state`. Corrected query succeeded. Preserve this as a query/schema mismatch, not a database fault.

## Reconciliation of earlier physical-transfer evidence

The newly reread R10–R16 artifacts materially change the interpretation of the research history:

1. **R10 pulley transfer:** unchanged R04 NCC tracker on a different physical apparatus obtained 153/270 correct, 58 wrong, 59 abstentions; one reference track had 56/90 accepted errors. This is evidence that confidence/acceptance is not reliable identity assurance. The 270 frame-point records are correlated within one recording, not independent trials.
2. **R12 optical trajectory transfer:** R02-v1 classified 10/11 correctly with one abstention, but class-balanced all-trial accuracy was 75%, below the 81.82% majority-class raw accuracy. Input was already-derived angle/time text, not RGB; filenames exposed nominal labels to the acquisition process; one source/apparatus family and session independence unknown. It is not visual perception evidence.
3. **R13 rotary sensor trace transfer:** 43/44 correct, 1 abstention, balanced accuracy 93.75%, majority baseline 81.82%; however, inputs were sensor angle/time CSV, labels came from public nominal filenames, repeats were from one setup with unknown session boundaries, and all 44 estimates had positive length bias. This is an exploratory signal-processing transfer, not RGB perception or independent LV-P01 evidence.
4. **R14 amplitude audit:** the 71.21% reduction in median nominal-length discrepancy is algebraically expected from applying the undamped finite-amplitude correction to a dataset already showing positive bias. All 44 cases improve by construction; it is not an independent model confirmation and the damped apparatus violates the idealized assumptions.
5. **R16 clock fixture:** 40/40 valid synthetic affine cases accepted and 280/280 deliberately invalid synthetic cases rejected; median maximum timestamp error 1.743 ms on valid cases. Useful software guard only. No real paired video/IMU timestamps were inspected.

These findings must not be collapsed into a single headline accuracy. The only fresh raw-video physical tests remain limited exploratory tracker transfer results (R03/R04/R10 and spent R22–R24); none supplies independently calibrated hidden-state truth plus independent physical sessions and blinded humans.

## R27 source access retest

The official Mendeley landing page still describes the 2026-01-30 CC BY 4.0 dataset, 1080p/120 Hz Nikon Z50 video and two IMUs, but does not establish independent session count or randomized concealed lengths.

A metadata-only GET to the documented public-dataset API endpoint `https://api.data.mendeley.com/datasets/zn5mpn79v3?version=1` returned **HTTP 401** with `WWW-Authenticate: Bearer ... invalid_token`. The official API documentation says dataset API operations use OAuth2; it also documents OAI-PMH as an unauthenticated route for harvesting repository metadata. No token is configured in this environment. No attempt was made to bypass authentication, scrape private endpoints, download payloads or open labels. The documented unauthenticated OAI-PMH endpoint was then queried with `Identify`; it returned a valid OAI-PMH 2.0 repository response for Mendeley Data at `https://data.mendeley.com/oai` (response date 2026-12-26T13:18:29Z). This verifies that the public metadata-harvesting endpoint is live, but Identify contains no dataset-level file inventory. No record identifier for this DOI was established, so no broad ListRecords harvest was initiated. Thus the exact file manifest, per-file sizes, checksums and smallest paired video+sensor unit remain unverified.

## Decision and next gate

- Keep R27 as a candidate for RGB-to-angle/trajectory and timing-alignment qualification only.
- Do not claim independent-session generalization, hidden-length classification, or superhuman perception from R10–R16 or R27.
- Next permissible source step: use the documented public OAI-PMH metadata route to identify what metadata it exposes for this DOI; if that does not provide file inventory, require a legitimate API credential or owner-provided manifest. Do not spend or acquire data until the complete paired unit and checksums can be established.
- If acquired, freeze RGB-only predictions before joining IMU values; use independent timing anchors with held-out residual checks; report angle error, visibility, abstention, drift and latency separately. IMU is a reference sensor with calibration/bias uncertainty, not perfect truth.
- Primary LV-P01 remains blocked on new owner-recorded randomized physical sessions, separate ground-truth custody, and blinded human responses. IRIS eight holdouts remain spent; RBO July holdout remains unopened. No old data are promoted to fresh confirmation.

## Accounting

No new physical sessions, predictions or human responses. No worker job was submitted because the existing worker has no registered source-audit job kind and the remaining task is an authenticated metadata-access gate. Paid spending remains **US$0 / US$300**.
