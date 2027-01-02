# R54 — evidence-coverage versus temporal-use diagnostic

Date: 2027-01-02 UTC
Status: literature-informed prospective diagnostic; no protocol amendment and no experiment run.

## Motivation

Two recent temporal-video studies sharpen a distinction that LV-P01 reporting should make explicit:

- TOC-Bench grounds questions in instance-linked event histories and reports interval coverage, separating evidence absent from model input from evidence present but not used correctly. It reports 47.1% best model accuracy, versus a three-person human average of 89.3% and a 30.4% random baseline. It finds weaknesses in repeated-event counting, exact ordering and rejection of unsupported premises.
- TempCloze separates semantic plausibility, temporal alignment and event progression. Its authors report alignment as the main bottleneck and selection instability under candidate reordering.

Sources:
- TOC-Bench, arXiv:2605.09904: https://arxiv.org/abs/2605.09904
- TempCloze, Findings of EMNLP 2026: https://aclanthology.org/2026.findings-emnlp.651/
- TempCloze preprint: https://arxiv.org/abs/2609.01515

These are external benchmark findings, not LiveVision Lab measurements.

## Proposed diagnostic for a future NEW development set

Keep the frozen LV-P01 protocol, endpoints, 360-trial plan, 18-session allocation, prompts, model choices and thresholds unchanged. This is an auxiliary diagnostic proposal only; it must not reinterpret spent IRIS holdouts or already revealed R03/R04 material.

Maintain two independently controlled records:

1. Evaluator-visible stimulus record: opaque trial ID, exact media bytes, canonical monotonic presentation timeline, frame sampling configuration and content hash. It must not contain source frame indices, ground truth, session identity or custodian mapping.
2. Custodian-only evidence record: source-frame/time alignment, independently annotated event intervals, object identity/visibility state, reference-track uncertainty and per-model-input evidence-coverage audit. This remains sealed until predictions are immutably committed.

For each preregistered event interval, classify evidence availability before scoring as covered, not_covered, or ambiguous. The exact minimum temporal evidence and coverage rule must be fixed on development material before future confirmatory sessions are acquired.

Do not silently remove not_covered or ambiguous trials from the primary endpoint. Report primary performance on all eligible trials, then show a clearly secondary diagnostic decomposition.

## Separate three failure modes

- Semantic/event recognition: was the correct physical event identified?
- Temporal alignment: was it placed in the correct interval/order?
- Progression/state tracking: were intermediate object states and transitions reconstructed consistently?

A final binary class answer cannot substitute for these diagnostics. Intermediate explanations must match independently annotated event records, not merely sound physically plausible.

## Avoid multiple-choice position shortcuts

The primary LV-P01 response remains a direct probability/class estimate with abstention, not a four-choice cloze question. If multiple choice is used on a separate development set, candidate order must be independently randomized and balanced; include an answer-position-only baseline. Candidate-order sensitivity is a nuisance diagnostic, not a basis for prompt/model tuning.

## Human comparison

Humans receive exactly the same evaluator-visible stimulus as the model, with the same viewing count and no custodian record. Human responses are frozen before truth is opened. Repeated judgments of one physical trial do not increase independent physical session count; uncertainty remains clustered by session and crossed by participant where design permits.

## Leakage and custody constraints

The custodian evidence record must never enter the model process, prompt, local VLM cache, worker job payload, evaluator export or public report before prediction commitment. The R52/R53 custody failure remains blocking: R54 does not solve Windows ACL isolation and does not authorize new blind packets.

All derivatives of one physical trial retain the same parent/session lineage and count as one physical observation. Frame-level rows, sampled views, alternate encodings and repeated model calls are not independent samples.

## Decision

Adopt this only as a prospective diagnostic design for new authorized development sessions, after the R52/R53 custody boundary is independently qualified. No existing frozen protocol or result is amended. No IRIS R01 holdout, RBO July material, casino stream or previously revealed physical clip was accessed.

## Execution status

- Literature review: completed.
- New physical media acquired: 0.
- Existing media or answer keys opened: 0.
- Code or local project changed: no.
- Predictions/frozen commitments: none.
- Human observations: 0.
- Confirmatory inference: none.
- Paid spend: US$0.
