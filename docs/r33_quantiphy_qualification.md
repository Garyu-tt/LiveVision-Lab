# R33 — QuantiPhy external benchmark qualification gate

Date: 2026-12-27 UTC. Public-source audit only; no dataset payload or labels downloaded, no model inference, no predictions.

## Finding

QuantiPhy is a useful adjacent benchmark for quantitative video-grounded kinematics, but it is not a substitute for LV-P01's independently randomized physical sessions.

The Stanford benchmark describes 3,289 video-question pairs from 568 unique videos and three source regimes: simulation, laboratory, and in-the-wild. Tasks estimate size, velocity, or acceleration from a video plus one physical prior. The benchmark reports a human comparison and emphasizes numerical rather than multiple-choice answers.

The official public test release withholds ground-truth answers. A 158-item validation split with answers is linked for development. A third-party mirror reports 159 validation items, so the exact count is not treated as settled; use the official linked release and record its manifest before any future run.

## Why this matters

- Useful external task family: video-grounded quantitative kinematics, with numerical error rather than subjective plausibility.
- Not a clean physical confirmation set: it mixes simulation, laboratory, and Internet sources, and the 3,289 QA instances are clustered within 568 videos. Statistical units must be videos (and, where available, recording sessions), not QA rows.
- The lab subset is potentially relevant, but instrument calibration, physical-session lineage, camera independence, and source-specific video licenses must be checked per source.
- The benchmark provides a prior in world units. Performance measures conditional inference given that prior, not unconstrained recovery of hidden state.
- Public videos may have appeared in model pretraining. A held-out benchmark label does not guarantee model-training novelty.
- The official test labels are withheld; do not scrape, infer, or tune against them. The public challenge submission deadline was 2026-10-23 23:59 AoE, already past as of this audit (2026-12-27).

## Decision

Qualified for literature/method comparison only; not acquired and not qualified as LV-P01 confirmation.

If used later, restrict initial exploratory work to the official validation split, freeze model/version/prompt before scoring, group all questions by source video, and report video-clustered uncertainty. Do not mix validation scores with the official test or claim new physical sessions. Check the original license for each video; CC-BY metadata does not override source-video terms.

## Next gate

Obtain the official validation manifest and source mapping, classify each source as simulation/lab/internet, and inspect provenance/license only for a small lab-only subset. Do not download the full corpus merely to discover metadata. Keep LV-P01 confirmation dependent on new randomized owner-authorized physical sessions with independently sequestered truth and blinded human responses.

## Host / operations

Public metadata and methods audit only. No local worker job, project installation change, queue mutation, physical data acquisition, or paid expense was needed. Owner Windows installation remains separate from public main; no pull or service restart.