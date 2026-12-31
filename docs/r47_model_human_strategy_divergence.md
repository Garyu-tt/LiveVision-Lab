# R47 — model–human strategy divergence and response-process audit

Date: 2026-12-31 UTC. Literature and analysis-design checkpoint only. No new physical or human data accessed; no protocol hash, endpoint, sample count, model, prompt, threshold, or frozen prediction changed.

## New public evidence

1. Li et al., *Human-Level Accuracy, Non-Human Strategies: Revealing Model-Human Divergence in Video Physical Reasoning* (ECCV 2026; arXiv:2609.22788). On Physion, V-JEPA2 reached 73.2% versus 74.2% human accuracy, yet model–human disagreement was 26.4% versus 4.8% human–human disagreement; reported agreement was approximately kappa 0.48 versus 0.91. The authors report category-specific reversals and non-human strategy fingerprints. This is evidence that aggregate accuracy parity does not establish behavioral equivalence, not evidence about LV-P01.
2. Li et al., *ViSTR-Bench: Can MLLMs Reason from Continuous Visual Cues in Dynamic Scenes?* (arXiv:2607.20868, 2026-07-23). Its 1,340 video-question benchmark separates motion perception, spatial relations, outcome prediction and physical dynamics. The authors report remaining gaps from human performance. This supports keeping intermediate perceptual measurements distinct from downstream physical inference.
3. Hanif et al., GRIP-V (arXiv:2611.38033v1). The benchmark's final-frame and shuffled-frame interventions are useful diagnostic precedents, but their simulated benchmark results are not imported into LV-P01.

No benchmark media, labels, model weights, or predictions were downloaded or accessed.

## Research decision

R38 correctly distinguishes a fixed named human panel from a population-level human claim. R47 adds a separate *response-process/strategy estimand* to prevent an accuracy-only interpretation.

For a future, independently custodied LV-P01 run, preserve the existing primary outcome (all-trial class correctness with abstention policy fixed in advance). Add secondary, predeclared observations only if they can be captured without exposing truth:

- model and each human's class probability/confidence and abstention;
- estimated period or intermediate measurement, if the protocol already requests it;
- a short structured reason code selected from a fixed taxonomy: visual localization/timing; event/cycle selection; physical-model assumption; numerical conversion; uncertain/abstain;
- optional qualitative explanation stored separately and never used as ground truth.

Do not force humans and models to produce identical verbal rationales. Compare observable outputs and error patterns, not stylistic text.

## Analysis plan to freeze before any new confirmatory data

1. **Primary accuracy:** retain the existing all-trial paired comparison. Report every human participant separately and the predeclared fixed-panel aggregate. No best-human selection.
2. **Paired disagreement:** for each same trial, calculate model–human disagreement and human–human disagreement. Report the full disagreement matrix and session-stratified estimates; do not infer equivalence from similar accuracy.
3. **Agreement:** report Cohen/Fleiss kappa only with prevalence and marginal distributions alongside it. Kappa is descriptive and must not replace accuracy, calibration, or paired disagreement.
4. **Calibration:** report Brier/log loss and reliability summaries only when probabilities are elicited identically and before answer release. Human confidence and model probabilities are not assumed to be psychometrically interchangeable.
5. **Strategy fingerprints:** compare predeclared error categories and conditional performance by physical mechanism/visibility regime. Categories must be assigned from observable evidence by blinded adjudicators or deterministic checks; do not infer a hidden strategy from a wrong answer alone.
6. **Dependence:** physical session is the replication cluster; participant is a repeated-measures factor crossed with sessions. With five humans, do not claim population-level human superiority from asymptotic participant-cluster inference. Use a design-matched simulation for any inferential H2 claim; otherwise report fixed-panel descriptive results.
7. **Multiplicity:** designate one primary endpoint. Mark all strategy, category and agreement analyses secondary/exploratory or adjust the familywise error plan before data collection.
8. **Missingness/abstention:** publish coverage and all-trial scores. No answered-only comparison and no post-hoc confident subset.

## Operational and scientific status

Authorized Alsalibi health and terminal audit on DESKTOP-PUHG2PP succeeded. Windows 11 host and interactive desktop available. Installed checkout remains clean at 5864035686e3efb0e8427bd5f100d6d058df0821. Cached origin/main is dcffc674a9a961472d86eed07488757aba2866bd; live GitHub main is 9eb95749f03b9cdf463713f41e4f97722b74adc2. GitHub compare confirms installed checkout is 189 commits behind and zero commits ahead. The terminal fetch did not advance beyond the cached ref; no pull or deployment update was made.

Both scheduled tasks LiveVisionLab-worker and LiveVisionLab-dashboard report Running. Runtime row reports worker_state=waiting, active_job=null, PID 22288, heartbeat 2026-12-31T07:15:50.046Z. SQLite opened read-only; PRAGMA quick_check=ok. The jobs table has exactly two completed jobs and no queued/running/failed/blocked jobs. state/inbox is empty. The only data root is iris/. Scheduler Last Run Result 267009 is consistent with SCHED_S_TASK_RUNNING in the earlier R38 audit; it was not treated as a fresh failure. No worker job was enqueued because the registered worker has no literature/design-analysis job kind.

## Limits

No new physical sessions, frozen predictions, human observations, chance comparison, or LV-P01 confirmatory result. IRIS R01's eight holdouts remain spent and unused; RBO July holdout remains unopened. No model inference, package installation, service restart, queue mutation, answer-key access, or active-window interaction. No paid expense; reported spend remains US$0 / US$300.
