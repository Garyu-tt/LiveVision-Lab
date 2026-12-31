# R47 — temporal necessity and static-frame shortcut audit

Date: 2026-12-31 UTC  
Status: design-only literature synthesis; no new LV-P01 data or predictions.

## Motivation

Hanif et al., *Watch, Don't Glance: A Procedurally Generated Video Benchmark for Temporal Geometric and Physical Reasoning* (arXiv:2611.38033, 2026-11-24) report that 81.1% of GRIP-V questions are motion-flagged. On their evaluated subset, final-frame-only input reduced baseline-adjusted performance by 14–15 percentage points for three of five tested models. The best reported model reached 55.6% overall against a 28.1% constant-answer baseline, while counterfactual reasoning remained weak.

These are results on a procedurally generated benchmark, not evidence about LV-P01 or physical pendulum recordings.

## LV-P01 implication

A high score on the full clip is not sufficient to establish temporal use. The analysis should distinguish:

1. **Static-frame sufficiency:** can a single preregistered frame classify the label?
2. **Temporal increment:** does the ordered sequence improve performance over that static baseline?
3. **Order sensitivity:** does a label-preserving temporal permutation alter the prediction?
4. **Nuisance leakage:** can metadata, background, scale, crop, or filename predict class without the motion signal?

The current physical protocol already includes static and shuffled controls. This note does not add trials, alter endpoints, or authorize reuse of spent IRIS material. It clarifies that the primary temporal claim must be a paired, session-clustered comparison between the frozen full-sequence estimator and a frozen static-frame baseline on the same *new* physical trials.

## Proposed reporting (not yet a protocol amendment)

For each new independent trial, preserve predictions from:
- full ordered sequence;
- preregistered single frame (frame index fixed before acquisition);
- shuffled sequence using a deterministic, label-blind permutation seed;
- metadata-only nuisance baseline.

All variants share trial_id and session_id and are repeated measurements, not independent samples. Report paired correctness discordances and session-cluster bootstrap intervals. Keep abstentions explicit and include them in coverage; do not score only accepted cases as the primary endpoint.

A static-frame model must be fitted only on development sessions and frozen before held-out sessions. Do not select the frame after seeing held-out outcomes. A shuffle control must preserve the exact frame multiset and timestamps policy must be explicit; otherwise it can introduce a speed/PTS confound rather than isolate order.

## Interpretation

- Full-sequence > static-frame supports incremental temporal information, not necessarily causal physical simulation.
- Full-sequence ≈ static-frame suggests the task may be solved from a snapshot or nuisance cues.
- Full-sequence > shuffled supports sensitivity to temporal order, but does not by itself prove correct physical reasoning.
- Metadata-only above chance indicates a leakage failure and blocks scientific interpretation.

## Evidence boundary

No new physical sessions, labels, model outputs, frozen predictions, human observations, or chance comparison were generated. No GRIP-V media, labels, model weights, or predictions were downloaded or used. IRIS R01's eight holdout clips remain spent and must not be reused. No casino material is involved.

## Source

Hanif et al. (2026-11-24), arXiv:2611.38033, *Watch, Don't Glance*. https://arxiv.org/abs/2611.38033
