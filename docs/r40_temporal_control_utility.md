# R40 — temporal-control manifest utility and evidence-separation audit

Date: 2026-12-29 UTC. Implementation qualification only. No source media, labels, model outputs, or physical/human records were accessed.

## Literature update

Two public works support treating temporal controls as paired diagnostics rather than independent samples:

- Hanif et al., GRIP-V, *Watch, Don't Glance: A Procedurally Generated Video Benchmark for Temporal Geometric and Physical Reasoning*, arXiv:2611.38033v1 (submitted 2026-11-24). It reports 40 sub-benchmarks, 1M generated questions, a five-rung task ladder, final-frame and shuffled-frame controls, and a human baseline on 7,720 questions. Its shuffled-order effects and final-frame drops are benchmark-specific, not LV-P01 evidence.
- Osmanli et al., *Grounding Video Reasoning in Physical Signals*, arXiv:2604.21873 (2026-04-23). It uses 1,560 clips from four video sources and six physics domains, with original, shuffled, ablated and frame-masked conditions and shared grounded event records. This supports explicitly separating temporal, spatial and semantic targets; it is not a matched pendulum dataset or independent-session validation.

## Implementation

Added `scripts/temporal_controls.py` and `tests/test_temporal_controls.py`.

The utility accepts an opaque trial/session record with frame identifiers, SHA-256 hashes, source indices and timestamps. It creates:

1. ordered frame references;
2. final-eligible-frame-only references;
3. a deterministic shuffled permutation of the exact same frame multiset.

It emits a model-visible manifest without source timestamps, source indices, session ID, class labels or permutation seed, plus a separate sealed mapping preserving source alignment and the public manifest hash. Output directory creation is exclusive to avoid overwriting prior commitments.

The utility does not decode images, resample timestamps, resize, transcode, or call a model. Operational filesystem separation and access control remain necessary; omission of metadata in JSON is not by itself a security boundary.

## Validation and retained failure

Nine unit tests were run using the existing project Python environment from an isolated temporary directory on DESKTOP-PUHG2PP. The first run exposed a test-harness import-name mismatch (1 test module import error); after correcting the temporary module name, the first functional run exposed an over-broad assertion that searched the explanatory disclosure string for the word “seed.” The test was tightened to inspect actual model-visible keys and frame-record keys. Final result: 9/9 PASS. These failures and correction are engineering evidence only.

## Interpretation constraints

- All three conditions are derivatives of one physical trial; they remain one inferential unit and one session cluster.
- The shuffled condition must use exactly the ordered condition's frame hashes, with no filenames, contact-sheet layout, API ordering metadata or timestamps leaking original order.
- A performance drop under shuffling indicates sensitivity to temporal order, not causal understanding.
- Final-frame stability can reflect static sufficiency or shortcut cues; interpret relative to the predeclared task, not as automatic failure.
- Preserve all-trial scoring, abstentions, and paired within-trial changes. Never split derivatives across partitions.
- Do not apply this utility to the exposed IRIS R01 holdouts or the unopened RBO July holdout. A future confirmatory set still requires new independently randomized physical sessions, sequestered ground truth, a frozen model/analysis, chance controls and a blinded human panel.

## Host audit

DESKTOP-PUHG2PP reachable through authorized Alsalibi. Installed checkout remains clean at `5864035686e3efb0e8427bd5f100d6d058df0821`; cached origin/main is `9266a93eecf98a0798d9279f0ee0b34c138e87ce`, 154 commits ahead, zero local commits ahead. No pull or deployment update was attempted.

Read-only SQLite audit: `PRAGMA quick_check=ok`; tables are jobs, checkpoints, events, hypotheses, datasets, runtime, reports and ledger. Exactly two jobs, both completed; 13 reports, 3 hypotheses, 1 dataset; inbox empty. Runtime key/value table reports worker_state=waiting, active_job=null, PID 22288, heartbeat `2026-12-29T13:16:10.718Z`. Both scheduled tasks report Running, last result 267009 (0x41301, task currently running). Dashboard task is Running. The earlier audit script mistakenly probed a non-existent `worker_state` table; the correct source is `runtime`. No database writes were made.

The first PowerShell-form audit command failed because the remote terminal is cmd-oriented; the corrected cmd invocation succeeded. A first SQLite one-liner failed from nested quoting; the diagnostic was moved to a temporary Python file and completed successfully. These were tooling errors, not project failures.

No worker job was enqueued: no registered job kind exists for manifest construction, and the bounded utility/test run did not justify adding a service job type. No package install, service restart, model download, local project mutation, physical acquisition, prediction or paid expense.

## Status

No new physical sessions, frozen predictions, human comparison, chance comparison or confirmatory result. IRIS R01's eight holdouts remain spent and unused; RBO July holdout remains unopened. LV-P01 frozen/draft protocol and endpoints remain unchanged. Paid spending remains US$0 / US$300.
