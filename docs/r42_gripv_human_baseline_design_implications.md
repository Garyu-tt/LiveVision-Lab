# R42 — GRIP-V human baseline and crossed-panel design implications

Date: 2026-12-30 UTC

## Scope

Freshly reviewed the public GRIP-V paper, *Watch, Don't Glance: A Procedurally Generated Video Benchmark for Temporal Geometric and Physical Reasoning*, arXiv:2611.38033v1 (submitted 2026-11-24). This is a literature-methodology audit only. No GRIP-V data, clips, labels, predictions or weights were downloaded or evaluated.

## Newly verified human-baseline details

The paper's human baseline covers 7,720 questions on 772 clips, drawn from the model evaluation subset. Each clip was answered by one annotator, who answered its ten questions; the median time per clip was 8.9 seconds. Three annotators contributed. The reported annotator accuracies were 88.1%, 88.8% and 97.0%; aggregate human accuracy was 91.2% on the same questions where the best model scored 61.1%.

This is useful evidence that a same-item human/model comparison is feasible, but it is not a fully crossed repeated-measures panel: one annotator per clip means participant effects and item/session difficulty are not separately identified at the clip level. The substantial annotator spread also warns against treating a pooled human percentage as a homogeneous population parameter.

## LV-P01 decision

Keep R38's distinction between a fixed-panel estimand and a broader human-population estimand. For the planned LV-P01 panel, retain the paired same-stimulus design and participant IDs in the evaluator-only table. If every participant rates every selected trial, analyze the crossed participant × physical-session structure; if assignment is incomplete, record the assignment mechanism and missingness before unblinding. Report each participant's descriptive accuracy and the prespecified panel aggregate. With only five participants, do not claim population-wide human superiority from asymptotic participant-cluster inference.

No change to the frozen/draft LV-P01 protocol, sample counts, endpoint, model, prompt, threshold or prediction commitments is authorized by this literature review. GRIP-V is procedurally generated and is not a substitute for new randomized physical pendulum sessions. Its benchmark scores must not be imported into LV-P01.

## Host observation

Authorized DESKTOP-PUHG2PP health and read-only state checks succeeded. Windows 11 online; installed checkout HEAD 5864035686e3efb0e8427bd5f100d6d058df0821, clean; worker and dashboard scheduled tasks Running; SQLite quick_check=ok; two completed jobs and no active/queued/failed/blocked jobs; inbox empty; data root contains only iris/. Worker heartbeat was 2026-12-30T01:15:48Z. RTX 3050 reported 4096 MiB total, 3776 MiB free, 77% GPU utilization at the observation time. No inference was started because the GPU was already substantially busy; no active window was touched.

One longer status/GPU command timed out after the status export began. The outcome was inspected with a fresh health check and a separate short GPU query; no state-changing action was taken.

## Limits and next gate

No new physical sessions, frozen predictions, human observations or chance comparison were produced. IRIS R01's eight holdouts remain spent and unused; RBO July holdout remains unopened. The local worker has no registered literature-audit job kind, so no queue job was submitted. No package install, deployment update, service restart or paid expense occurred.

Next scientific gate remains acquisition of new owner-authorized physical sessions with randomized hidden length, matched visible equilibrium/scale, independent sequestered ground truth and a frozen session-disjoint test. GPU inference should wait until the RTX 3050 is no longer heavily utilized and the exact local model/cache is verified.
