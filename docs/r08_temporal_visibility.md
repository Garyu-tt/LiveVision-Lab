# R08 — temporal identity, explicit missing observations and cue failure

2026-12-21 UTC. Hypothesis: causal motion history plus an explicit null assignment can reduce false visibility during occlusion; an additional independent appearance measurement may help reacquisition but can fail under cue shift or a plausible impostor. This is a new synthetic engineering fixture, not a physical or human-comparison experiment.

## Frozen protocol and evidence

72 generated sequences (six conditions, 12 sequences each), 32 frames per sequence; frame zero is seeded with known identities and excluded from scoring. 2,232 post-seed frames, 4,464 point opportunities per method (4,200 visible, 264 hidden). The planar camera, pivot and lengths are known exactly. Smooth sinusoidal joint angles are synthetic kinematics, not a physical dynamics simulation. Three random distractors per non-clean frame; Gaussian pixel and appearance noise. In occlusion/impostor conditions one target is absent for 11 frames. The impostor is deliberately placed on a plausible linkage and approximately matches motion; cue-matched vs cue-mismatched impostor is confounded with which target is hidden (session parity). The cue-shift scenario reverses target appearance after frame 12; motion-jump changes the second angle abruptly. Appearance is an artificial scalar measurement, not extracted from pixels or a trained model.

Compare (1) framewise pairwise geometry inspired by R07, using R08 tolerance (not an exact R07 replay); (2) causal constant-velocity history, joint candidate assignment, null per target and ambiguity margin, with bounded time since accepted observation; (3) the same with a fixed seed-appearance cue and bounded cue-assisted recovery after a longer gap. The latter comparison changes both appearance cost and long-gap recovery behavior, so it is not a pure one-factor cue ablation. Null means no accepted observation, not certain occlusion or inferred absence. Track state updates only on accepted observations; a wrong accepted match can still contaminate the state. Scoring counts correct visible ID and distance <=5 px, visible incorrect acceptance, visible abstention and hidden false-visible acceptance separately. No statistical IID interpretation of adjacent frames.

Code frozen [78efba8](https://github.com/Garyu-tt/LiveVision-Lab/commit/78efba8766164b05b6047f53c50a74931ffb6dc6) before generation. Separate observation/truth files; predictor reads observations only; seed identities provided on frame zero only. Predictions and observations published [3f96779](https://github.com/Garyu-tt/LiveVision-Lab/commit/3f96779b29ee556eb0b5cfae13aa803846e34411) before scoring. Truth and scores published [8c86ad8](https://github.com/Garyu-tt/LiveVision-Lab/commit/8c86ad8e5f0e84f4e753260ff1531d1c0459af62). Same author designed generator and algorithm; no independent blinding. Six deterministic guards passed, including identical measured candidate ambiguity and no state update for empty observations.

SHA-256 observations f0b260a5bd11957d87c8b81bb9aa2454a72194ff24aef83cf9c9fe8a7dfa5127; predictions 9af07a3c888c39ea61bc6a9c187aa2d45872aa09b44eefa30dd0c63b1cb53594; truth bc88866cd2a25afcc70d80eca6448c42826a00bb4f26a800fc6036b23c70c92a.

## Results

Visible correct / wrong / abstain:

| Scenario | Geometry | Temporal | Temporal + cue/recovery |
|---|---:|---:|---:|
| Clean | 714 / 0 / 30 | 744 / 0 / 0 | 728 / 0 / 16 |
| Clutter | 651 / 1 / 92 | 706 / 1 / 37 | 711 / 3 / 30 |
| Occlusion | 452 / 6 / 154 | 474 / 1 / 137 | 499 / 1 / 112 |
| Plausible impostor | 506 / 8 / 98 | 574 / 1 / 37 | 576 / 0 / 36 |
| Appearance shift | 654 / 0 / 90 | 737 / 0 / 7 | 252 / 49 / 443 |
| Motion jump | 647 / 1 / 96 | 520 / 2 / 222 | 567 / 5 / 172 |
| Total (4,200 visible) | 3624 / 16 / 560 | 3755 / 5 / 440 | 3333 / 58 / 809 |

Hidden false-visible acceptance, denominator 132 hidden opportunities each: ordinary occlusion 18 / 5 / 2; plausible impostor 108 / 112 / 65. In impostor condition, even cue/recovery variant accepts a false identity on 49.24% of hidden opportunities. Motion memory alone worsens this specific error versus geometry. Fixed appearance costs break under cue reversal. Abrupt motion also harms history-based variants. No variant qualified for deployment; retain R04 incumbent. Do not select thresholds on these disclosed sequences and present their replay as independent confirmation.

Next: factor cue gating vs recovery separately, use explicit unobserved vs uncertain/reacquired state, test identical observation histories with counterfactual identities, and qualify on new physical sequences with visibility reference. Prefer an externally labeled small tracking set before running another matched generator. TAP-Vid (NeurIPS 2022, https://proceedings.neurips.cc/paper_files/paper/2022/hash/58168e8a92994655d6da3939e7cc0918-Abstract.html; https://tapvid.github.io/) includes real videos and point-level visibility; annotations CC BY, source-video licenses individually apply, no asset acquired. TAPVid-MV https://tapvidmv.github.io/ has multi-view calibrated tracks and CC BY-NC plus source-specific terms; candidate only. Neither alone establishes the hidden-length or paired human endpoint. No new independently measured physical material in inbox or data root (IRIS only). Existing R01/other development evidence remains spent.

## Operations

Owner endpoint recovered from R07 offline: installed HEAD 5864035, clean working tree, both tasks running, heartbeat fresh (2026-12-21 13:15:52 UTC), 2 completed jobs and no pending/running/failed/blocked, inbox empty, SQLite read-only quick_check ok. Initial shell quoting made the SQLite check fail; corrected via encoded PowerShell and read-only Python. Executed finite standard-library Python in separate temporary shallow clone using existing Windows venv; no install, restart, active-window interaction or paid expense. Worker only registers four job kinds; no multi-object visibility scorer, so not delegated. Git author set only per commit because identity unset in installed repo. No third-party game interaction.
