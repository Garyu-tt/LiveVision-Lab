# R39 — temporal-information controls for LV-P01

Date: 2026-12-29 UTC. Literature/methodology checkpoint only. No local host was reachable in this cycle; no local state, queue, services, media, predictions, or database were accessed or changed.

## New literature

Hanif et al., *Watch, Don't Glance: A Procedurally Generated Video Benchmark for Temporal Geometric and Physical Reasoning* (GRIP-V), arXiv:2611.38033v1, submitted 2026-11-24 and announced 2026-12-01: https://arxiv.org/abs/2611.38033. The benchmark reports 40 sub-benchmarks, 2,500 clips per sub-benchmark, ten questions per clip, and a five-rung task ladder. Its key methodological contribution for LV-P01 is the use of final-frame-only and frame-shuffled controls to test whether answers depend on temporal evidence. It reports that final-frame controls reduce baseline-adjusted performance for several evaluated models and that frame shuffling reduces performance for the strongest tested models. These are results on its own procedurally generated benchmark, not evidence about LV-P01.

## Decision: add a non-confirmatory temporal-control specification

Do not change the frozen/draft LV-P01 protocol, sample counts, prompts, model, thresholds, or endpoints. For a future *new* physical development set only, predefine three matched input conditions from each source clip:

1. Ordered video: original sampled frames and timestamps.
2. Final-frame-only: the last eligible frame, same question and answer format.
3. Shuffled frames: exactly the same sampled frames as condition 1, permuted by a deterministic seed committed before inference; retain original timestamp values only in a sealed audit record, not as model-visible ordering metadata.

All derivatives remain grouped with their source trial and physical session. They are repeated diagnostic conditions, not independent samples. Report within-trial changes in probability, accuracy, calibration, and abstention; use paired/session-aware uncertainty. A performance drop under shuffling is evidence of sensitivity to temporal order, not proof of causal understanding. A stable score under final-frame-only may indicate static shortcuts or that the final frame itself is sufficient; it is not automatically a failure unless the preregistered question requires temporal information.

The control is valid only when filenames, metadata, prompt, frame count (except the explicitly single-frame condition), resizing, compression, and model settings are controlled. For shuffled inputs, do not accidentally expose the original order through filenames, timestamps, contact-sheet layout, or API ordering metadata. Record exact frame indices and deterministic permutation seed in the sealed audit manifest.

## Interpretation safeguards

- Never split derivatives of one physical trial across development/calibration/held-out partitions.
- Never count three conditions as three physical trials.
- Do not use the already exposed IRIS R01 held-out clips to tune or validate this control.
- Do not open RBO July holdout.
- A temporal-control result is diagnostic and cannot substitute for independent physical sessions, an independent answer custodian, chance controls, or paired human comparison.
- Preserve abstentions and all-trial scoring; do not select only examples where ordered video succeeds.

## Operational status

Authorized Alsalibi read_file and device_health calls both returned DEVICE_OFFLINE for device dev_whuCadpo5GPcDxNy. Therefore the project checkout, SQLite, inbox, worker, dashboard, heartbeat, GPU, and local logs could not be inspected in this cycle. No claim is made about their current state. No terminal command, restart, enqueue, installation, model inference, acquisition, or local write was attempted after the offline result.

Repository source files and prior R38 checkpoint were read through the authorized GitHub connection. This note is a literature-derived design proposal only. No benchmark media or labels were downloaded or accessed. No paid expense; cumulative reported spend remains $0 / $300, subject to owner-side accounting.

## Reference

Hanif et al., GRIP-V, arXiv:2611.38033v1 (2026-11-24): https://arxiv.org/abs/2611.38033.
