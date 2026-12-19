# IRIS-P01: descriptive physical-video pilot

Eight heldout recordings were processed after four development recordings.
The outcome is the author's 0.50 m versus 1.50 m release-height setting.
The source videos show a real ball falling away from a downward-looking camera.
The VLMs saw **measured-radius silhouettes**, centered and scaled to a common
first-frame radius. They did not receive raw physical video or simulated
physical trajectories. Each contact sheet contains 16 samples at 60 fps.

## Main results

| Method | Correct / 8 | Accuracy | Brier | Interpretation |
|---|---:|---:|---:|---|
| Native ChatGPT researcher | 8 | 100% | 0.02250 | Blind predictions committed before truth; subjective probabilities |
| SmolVLM2 500M, corrected token-family adapter v2 | 4 | 50% | 0.25647 | Actual local CPU inference; conditional token score is uncalibrated |
| Fixed classical initial-contraction estimator | 4 | 50% | 0.31250 | Failed to generalize from four development clips |
| Uniform probability baseline | 4 | 50% | 0.25000 | p=0.5 for all trials; ties classified as positive |
| Raw static late-ball-size nuisance control | 8 | 100% | 0.06250 | Demonstrates a capture/setup shortcut |
| Raw background-brightness nuisance control | 8 | 100% | 0.06250 | Demonstrates a capture/setup shortcut |
| Frozen-motion control | 4 | 50% | 0.31250 | Same classifier, no radius change |
| Shuffled-motion control | 4 | 50% | 0.31250 | Same classifier, deterministic temporal permutation |

The original SmolVLM v1 scored 6/8 with Brier 0.23033, but its adapter considered
bare A/B tokens while omitting dominant whitespace-prefixed alternatives. It
could disagree with the model's generated answer. That number is retained in
the JSON as a failed scoring-adapter experiment, **not** the qualified local
model result. The v2 repair was separately frozen while its developer remained
blind to labels and correctness; it did not replace or erase v1. The original
first trial also repeated exactly in a fresh model process.

Mean measured preprocessing latency for the classical pipeline was 12.53 s
per source clip, including 4K HEVC decoding, tracking and stimulus preparation.
Mean v2 local VLM latency was 27.88 s per contact-sheet trial on the execution
CPU. These have different timing boundaries; they are not a controlled
end-to-end speed comparison. Native assistant per-trial latency was not
measured. No claim about RTX 3050 inference speed follows from these CPU runs.

## Why 8/8 does not establish superhuman perception

There are no human-observer measurements. Only two capture setups are
represented, and each is associated with a different class. The raw static
and background controls confirm that the original corpus contains shortcuts.
Foreground normalization removes several visible shortcuts but cannot prove
that camera geometry and session effects have been removed from the motion
representation. Therefore causal hidden-height recovery and generalization to
new physical sessions remain unproven.

There are eight source units, not 128 independent frames. IID p-values are
suppressed. Bootstrap intervals from only two confounded setups are not a
reliable estimate of generalization uncertainty; a success-only bootstrap
interval of [1,1] would not imply certainty. Brier, log loss and ECE are
descriptive sample values, not demonstrated confidence calibration. Public
dataset contamination cannot be excluded for the native assistant.

## Source resolution, frame rate and codec stress test

All 56 condition-trial evaluations reuse the same eight source clips. The
classifier was not refitted. Spatial and temporal variants transform full-scene
real decoded source pixels; codec variants add an H.264 generation after a
320-pixel-wide RGB decode.

| Condition | Correct / 8 | Brier | Coverage |
|---|---:|---:|---:|
| Width 320, 60 fps | 4 | 0.3125 | 100% |
| Width 160, 60 fps | 5 | 0.2500 | 100% |
| Width 80, 60 fps | 4 | 0.3125 | 100% |
| Width 320, 30 fps | 7 | 0.1250 | 100% |
| Width 320, 15 fps | 4 | 0.2500 | 0% |
| Width 320, 60 fps, H.264 CRF 18 | 7 | 0.1250 | 100% |
| Width 320, 60 fps, H.264 CRF 38 | 6 | 0.1875 | 100% |

At 15 fps there are fewer than two observations in the frozen 50 ms initial
slope window, so all eight trials abstain and retain p=0.5 for primary scoring.
This is a limit of this estimator, not proof that physical inference at 15 fps
is impossible. Nonmonotonic changes in this small pilot show measurement
sensitivity; they do not establish that lower frame rate or stronger compression
generally improves perception. The full-source baseline was decoded again and
all eight decisions reproduced exactly.

## Reproducible acquisition and processing

The public acquisition manifest is `experiments/iris_pilot_manifest.json`.
It pins the dataset revision and all twelve exact SHA-256 values and sizes.
The stdlib downloader rejects unexpected metadata/content, writes `.part`
files before atomic replacement, and skips verified existing source videos.
The fixed selection totals 263,659,161 bytes and the downloader enforces a
264 MB cap. No token, hosted inference provider or paid API is required.

```bash
python scripts/fetch_iris.py --destination data/iris
python scripts/prepare_iris.py --source data/iris --output runs/iris_pilot
python scripts/score_iris.py predict --output runs/iris_pilot
python scripts/ablate_iris.py --manifest runs/iris_pilot/private/opaque_media_manifest.json --output runs/iris_pilot
```

Independent model/human predictions must then be committed before scoring
against the separate truth mapping. New preparation generates fresh opaque
IDs. For historical byte-exact reconstruction, the evidence bundle retains
the original frozen source tree and its hash manifest. Current source includes
subsequent local-file/protocol restrictions and artifact-directory fixes, with
no estimator retuning. Six real decoded frames were verified bit-identical
after those I/O changes. The published eight-trial set is now spent and should
not serve as fresh confirmation after future model/prompt changes.

## Data provenance and license

Dataset: [IRIS on Hugging Face](https://huggingface.co/datasets/rasulkhanbayov/IRIS).
Revision: `d880e23bdd462f9f64e09fada43d250ac309cfa2`.
Authors: Rasul Khanbayov, Mohamed Rayan Barhdadi, Erchin Serpedin, Hasan Kurban,
ECCV 2026, [doi:10.1007/978-3-032-37324-3_20](https://doi.org/10.1007/978-3-032-37324-3_20).
The source data is CC-BY-NC-4.0 for noncommercial research. Source videos,
private host paths and NPZ arrays are not included in this public result
directory. Dataset terms remain distinct from the project's software license.
