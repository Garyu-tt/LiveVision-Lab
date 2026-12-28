# R37 — matched-evidence ladder for LV-P01

Date: 2026-12-28 UTC. Literature synthesis and protocol-design audit only. No benchmark media, labels, or predictions accessed. No change to the frozen/draft LV-P01 physical protocol and no new confirmatory endpoint.

## New literature

SeeWorld (Xiang et al., arXiv:2612.14728v1, submitted 2026-12-09) presents 551 physically aligned triplets (1,653 questions) over 57 simulated/real scene pairs (114 videos). Each triplet matches the physical scenario and target quantity across: (L1) a paper problem with conditions supplied, (L2) a corresponding simulated video, and (L3) a real-world laboratory recording. The authors report a substantial modality gap; their example GPT-6.1-Sol scores 96.4%, 52.6%, and 25.6% across those levels. They identify visual measurement as a major simulated-video bottleneck and event/stage selection plus unsupported physical assumptions as prominent real-video failures. They also report that metric-distance reasoning depends on physical scale and camera intrinsics, and warn that process judges can attribute downstream consequences of one upstream error as multiple independent defects.

Source: https://arxiv.org/abs/2612.14728 (v1, 2026-12-09). This is a recent preprint, not independent validation of LiveVision Lab. The paper's aggregate model scores are not imported or compared with LV-P01.

## Research decision

Adopt the *diagnostic structure*, not the benchmark scores or test data. LV-P01 remains the primary real-physical hidden-length experiment. Add a separately reported, non-confirmatory matched-evidence diagnostic only after a new physical session set and its answer custody are established.

For each newly constructed physical scenario, prepare the following paired diagnostic conditions from the same registered scenario specification:

1. **Symbolic calculation control (S0):** provide the actual measured length, displacement/angle, gravity and stated idealized model. Ask for the period. This checks arithmetic/model implementation; it is not perception and cannot count toward H1.
2. **Synthetic-video diagnostic (S1):** render a matched trajectory from a separately versioned simulator with hidden class labels. Supply only the video and the same permitted nuisance metadata as the real condition. This measures visual extraction under a known simulator; it is not physical confirmation.
3. **Real-video primary condition (S2):** use the new physical session's blinded recording, with the length and answer mapping held by an independent custodian. This alone contributes to LV-P01 H1/H2.
4. **Optional measurement-oracle ablation (S3):** supply frozen, independently measured image-space bob coordinates and timestamps instead of pixels. The difference S2→S3 diagnoses visual localization/timing; S3 is not a replacement primary result.

S0–S3 must use the same target definition, unit, answer format, model revision, decoding settings, and trial-level IDs. Keep all variants from a scenario/session in the same split. A simulation paired with a real trial is a diagnostic pair, never an additional independent physical session. Never split frames or derivatives across development/calibration/confirmatory partitions.

## Failure attribution without double counting

Record raw observables separately from final answer: detected bob center and confidence; valid timestamp sequence; estimated period and uncertainty; selected oscillation interval/event; model-assumption flags; final length class/probability/abstention.

For each failed trial, assign one *primary earliest supported failure stage*: (a) visual localization/timing, (b) event or cycle selection, (c) physical-model mismatch, (d) numerical/calibration conversion, or (e) answer formatting/abstention. Later consequences may be listed as secondary symptoms but are not counted as independent root causes. Automated LLM judging is not the ground truth for this taxonomy; use deterministic residuals where possible and blinded human adjudication for ambiguous cases.

## Leakage and independence gates

- An answer custodian who does not run the model retains physical length, class, and session mapping.
- Hash source recording, extracted frames, timestamps, code, model weights/revision, prompt, and prediction packet before any answer release.
- Strip audio, filenames, directory order, creation timestamps and operator cues from model/human inputs. Audit duration and codec metadata as possible nuisance channels.
- The same physical session and all its derivatives stay in one partition.
- The synthetic generator, simulator parameters, and synthetic test seeds are versioned; no test-seed tuning. Synthetic success is never reported as real-world accuracy.
- Human observers see exactly the same S2 stimuli under a fixed viewing/time protocol and submit predictions before truth release. Human responses are paired by physical trial; uncertainty is clustered by session and participant.
- Chance baseline preserves the actual within-session class balance and prediction/abstention policy. Report coverage and all-trial scores; do not score only confident cases.
- If the independent custodian, independent measurement provenance, or session separation is absent, mark the run exploratory and do not call it confirmatory.

## LV-P01 status and non-changes

The existing 360-run / 18-session design (80 development, 80 calibration, 200 held-out) remains a draft plan, not completed data. The proposed 20 cm / 40 cm lengths and 30 fps feasibility calculation remain idealized. This R37 note does not change class labels, sample sizes, endpoints, thresholds, prompts, model selection, or the protocol hash. It does not authorize acquisition of third-party footage. The eight IRIS held-out clips remain spent and unused; QuantiPhy validation remains exposed/development-only; RBO July holdout remains unopened.

## Operational scope

This was a bounded literature/methodology task. No worker job was enqueued because the registered queue has no literature-audit job kind. No model inference, video download, package installation, deployment update, service restart, or paid expense. Paid spending remains US$0 / US$300.

## References

- Xiang et al. (2026-12-09), *SeeWorld: From Solving Physics to Seeing Physics*, arXiv:2612.14728v1: https://arxiv.org/abs/2612.14728
- Existing LV-P01 design: docs/physical_protocol.md
- Existing operations/queue constraints: docs/operations.md
- IRIS pilot limitations: results/iris_pilot/README.md
