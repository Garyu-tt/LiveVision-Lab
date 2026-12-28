# R36 — Physics-IQ Verified scope and operational heartbeat audit

Date: 2026-12-28 UTC. Literature/operations audit only; no dataset payload, labels, test media, or predictions accessed.

## Public benchmark finding

The official Google DeepMind Physics-IQ repository now recommends Physics-IQ Verified as the revised variant. Its stated inputs are real recordings at 3840x2160/30 fps, with three camera viewpoints per scenario and two recordings per scenario (with documented exceptions). The benchmark evaluates physical plausibility of generated videos against real physical recordings, not inference of a hidden scalar state from a single observed trajectory. Its leaderboard explicitly prohibits using test data to improve a submission, including best-of-N selection or prompt rewriting. Public leaderboard entries are dated and should be treated as self-reported unless independently reproduced.

The Physics-IQ Verified paper (arXiv:2606.18943, 2026-06-17) reports an audit that refines 57.6% of samples and improves 34.8% of prompts; in a six-model comparison it reports Kendall tau 0.46 between rankings before/after refinement. These results support the importance of prompt/ground-truth quality and sample-level scoring, but do not validate LV-P01 or provide a human baseline for hidden-length inference.

Decision: use Physics-IQ Verified only as a methodological reference for provenance, nuisance control, and test-set protection. Do not import its leaderboard scores into LV-P01, do not access its test media for tuning, and do not conflate video generation realism with physical state estimation.

Sources:
- https://github.com/google-deepmind/physics-IQ-benchmark
- https://arxiv.org/abs/2606.18943

## Owner-host operational recheck

Authorized Alsalibi health: DESKTOP-PUHG2PP online, Windows 11 interactive desktop available.
Installed checkout: 5864035686e3efb0e8427bd5f100d6d058df0821, clean; branch main is 130 commits behind origin/main and has no local commits ahead. Do not pull into the running deployment without a separate migration/compatibility audit.
SQLite opened read-only: PRAGMA quick_check=ok; jobs grouped by state: completed=2 only; reports=13; hypotheses=3; datasets=1. state/inbox is empty. runtime reports worker_state=waiting, active_job=null, and heartbeat 2026-12-28T13:16:13.705+00:00 (fresh at audit). Worker and dashboard scheduled tasks both report Running.
Important correction: LastTaskResult decimal 267009 equals hexadecimal 0x41301, Windows Task Scheduler SCHED_S_TASK_RUNNING. It is the documented status indicating the task is currently running, not an unexplained failure code. No service restart required. No queue job was submitted because this literature audit has no registered worker job kind.

## Scientific status

No new physical sessions, frozen predictions, model evaluation, human comparison, or chance comparison. IRIS eight held-out clips remain spent and unused; RBO July holdout remains unopened. LV-P01 remains a draft pending new authorized physical sessions and an independent answer custodian. No protocol changes. Paid spending US$0 / US$300.
