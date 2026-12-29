# R38 — H2 human-comparator estimand and participant dependence

Date: 2026-12-29 UTC. Methodological audit only. No human or physical data accessed; no protocol hash, sample count, model, prompt, threshold, or frozen prediction changed.

## Why this checkpoint is necessary

The current LV-P01 protocol proposes at least five human observers, each responding to the same blinded physical clips, and suggests an average participant accuracy as the human comparator. The earlier R02 power simulation instead models one fixed paired binary human comparator. Those are different estimands and dependence structures. R02 power figures therefore cannot be presented as power for the planned five-observer panel.

A participant answers many trials, and all participants answer trials drawn from the same physical sessions. The data are crossed/repeated: observations share both participant and session effects. Treating every human response as an independent trial would overstate information. Treating five observers as five independent physical sessions would also be wrong.

## Frozen-design recommendation (not a protocol amendment)

Keep the existing 360-run / 18-session draft and all current endpoints unchanged. Before any confirmatory H2 run, add a separate H2 statistical analysis plan that states:

1. **Target population.** Decide whether the claim concerns this fixed, named panel or a broader population of human observers. With only five participants, the defensible default is a descriptive comparison to this fixed panel; five participant clusters are not enough for reliable asymptotic participant-cluster inference to a broad human population.
2. **Human comparator.** Report each participant's balanced accuracy and calibration separately. Define the panel aggregate before data collection (for example, unweighted mean of participant-level balanced accuracies). Do not silently substitute majority vote, best human, or pooled trial responses after seeing results.
3. **Paired trial estimand.** For each physical trial, retain the AI outcome and every human outcome. The AI-versus-panel difference must preserve trial pairing. Report the participant-level distribution and trial-level paired differences, not only one pooled accuracy.
4. **Dependence.** Session is the physical replication cluster; participant is a repeated-measures factor crossed with sessions. A session-only sign-flip analysis may answer a fixed-panel question under its symmetry assumptions, but it does not create population-level inference over humans. Ordinary two-way cluster-robust asymptotics are unreliable with only five participant clusters. Use a design-matched simulation and a method justified for the actual number of participant and session clusters; if uncertainty cannot be estimated credibly, report H2 descriptively and make no superiority claim.
5. **Abstention.** Fix a common scoring rule for abstentions and missing responses. Report coverage and all-trial performance. Do not compare AI answered-only accuracy with human all-trial accuracy.
6. **Power.** Recalculate only from development/calibration data or explicitly labelled sensitivity assumptions. Simulate participant heterogeneity, trial difficulty, session effects, paired AI-human outcomes, missingness/abstention, and the exact planned test. Do not reuse R02's 10 pp power numbers as if they applied to five observers.

## New literature relevance

- HumanPhys (arXiv:2610.14679, 2026-10-10) describes labels derived from sensor calibration, source metadata, or renderer state rather than estimators on benchmark frames. Its human-centric targets are not LV-P01, but its label-provenance discipline is relevant. No dataset or labels were accessed.
- PhysVidBench (Findings of EMNLP 2026, October 2026) separates visual caption extraction from language-based physical QA and reports better alignment with human judgment than direct VLM judging in its own generated-video task. This supports keeping perception evidence and downstream reasoning separately auditable; it is not an LV-P01 benchmark or a human superiority baseline. No data or labels were accessed.

## Operational and scientific status

Authorized Alsalibi audit on DESKTOP-PUHG2PP: installed checkout clean at 5864035686e3efb0e8427bd5f100d6d058df0821, origin/main 9266a93eecf98a0798d9279f0ee0b34c138e87ce (154 commits ahead; zero local commits ahead). SQLite read-only PRAGMA quick_check=ok; jobs: completed=2 only; reports=13, hypotheses=3, datasets=1; inbox empty. Worker runtime waiting, no active job, heartbeat 2026-12-29T01:16:21.679Z. Both scheduled tasks Running; 0x41301/267009 is SCHED_S_TASK_RUNNING. RTX 3050 Laptop GPU present, 4 GiB VRAM, 3962 MiB free, 0% utilization. The visible Hugging Face cache contains faster-whisper-base only; no LV-P01 VLM weights were identified there. No model was loaded or installed.

No worker job was enqueued: the registered worker has no statistical-design simulation kind, and adding one would require code/schema work outside this bounded audit. No queue mutation, service restart, package installation, model download, physical acquisition, prediction, or paid expense.

IRIS eight held-out clips remain spent and unused. QuantiPhy validation remains exposed/development-only. RBO July holdout remains unopened. No new physical sessions, frozen predictions, human comparison, chance comparison, or LV-P01 confirmation. Paid spend US$0 / US$300.
