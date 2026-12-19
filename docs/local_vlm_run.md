# Local SmolVLM baseline: execution record

## Scope

The pilot runs an actual local model, **HuggingFaceTB/SmolVLM2-500M-Video-Instruct**, on CPU. It does not use an LLM API, a paid inference service, browser automation of ChatGPT, or an unofficial ChatGPT endpoint. ChatGPT's separate native visual judgments are recorded by the parent researcher before unblinding.

Inputs are **derived real-measurement silhouette contact sheets**, not raw physical video. Each sheet contains 16 ball-radius measurements extracted from a real IRIS video, displayed as centered circles and normalized to the same initial radius. Background and texture have been removed. Rendering these measurements as circles does not make them a physics simulation, but it does remove much of the original visual task. Success here would demonstrate recognition of a transformed time-series representation, not end-to-end video perception.

The source recording agent owns acquisition, permission verification, radius extraction and hidden labels. This runner only opens the four permitted labeled development sheets and opaque-name PNG files in `blind/`. It does not open the evaluator's `private/` directory.

## Pinned model and environment

- Official repository: <https://huggingface.co/HuggingFaceTB/SmolVLM2-500M-Video-Instruct>
- Immutable revision resolved from the official model API: `4cde9d208e19519c36917aa170fffc7e381aa0ad`.
- License declared by the official card: Apache 2.0.
- Runtime: isolated `.venv-livevision` in this temporary research workspace. No packages installed on the owner's laptop.
- CPU float32, SDPA attention, two intra-op threads, one inter-op thread; seed `20261219`; deterministic Torch algorithms requested.
- Image longest edge 512 pixels, image splitting disabled. This resize is a model-specific input transform; native ChatGPT viewing is not guaranteed to have identical internal resolution.
- Greedy generation with `max_new_tokens=32`, no sampling.
- Remote Python code disabled, model/processor loaded with `local_files_only=True` after explicit official-model download.
- Exact Python and package versions are saved in each run's `protocol.json` and `model_metadata.json`.

CPU settings deliberately differ from the official card's CUDA/Flash Attention example. No GPU-memory or speed claim is inferred from this CPU run. The card's benchmark scores do not estimate performance on this experiment.

## Fixed prompt and examples

The complete immutable prompt is saved as `prompt.txt` in the run directory before inference. Its SHA-256 is included in `protocol.json` and model metadata. Class **A** means release height **0.50 m**, class **B** means **1.50 m**.

Each of the eight held-out predictions receives the same four development images in this order:

1. `development_50_01.png`, class A.
2. `development_150_01.png`, class B.
3. `development_50_02.png`, class A.
4. `development_150_02.png`, class B.

The final image is the unlabelled held-out sheet. The prompt was agreed with the parent researcher before local inference or test-label access. Neither prompt selection nor threshold selection uses held-out correctness.

## What the score means

The original v1 runner used only bare single-token `A` and `B`. That is a **scoring adapter failure** for this tokenizer: it excluded valid space-prefixed tokens ` A` and ` B`. The original files and exact original sources are retained under `local_vlm_run01/`; a fresh-process replay under `local_vlm_repeat_first/` reproduced the same first prediction exactly. These results must not be silently replaced or presented as a successful model comparison.

After auditing raw outputs but **before this predictor accessed any held-out correctness or labels**, v2 was frozen as an explicitly exploratory adapter correction. It enumerates the tokenizer vocabulary and selects every single token whose decoded text, after whitespace stripping, is exactly `A` or `B`. For this pinned tokenizer the complete families are:

| Class | Token IDs | Decoded forms |
|---|---|---|
| A | 49, 330 | `A`, ` A` |
| B | 50, 389 | `B`, ` B` |

Let `S_A` and `S_B` be these disjoint sets. The stored v2 value is:

```text
p = sum(exp(logit[t]) for t in S_B)
    / sum(exp(logit[t]) for t in S_A union S_B)
```

The calculation uses stable logsumexp and softmax. This remains a **relative next-token likelihood conditional on choosing an A/B token family**, not a calibrated probability that the hidden physical state is B. The runner records full-vocabulary allowed mass, bare-token mass, both family log scores, the top five next tokens and a separate greedy raw answer. The candidate sets were selected by an output-format rule, never by held-out accuracy. V2 is exploratory because it was changed after observing held-out raw-output behavior, even though no correctness was consulted.

The forced choice is B for `p >= 0.5`, otherwise A. A prose raw answer does not silently replace this score. In particular, mentioning the label of a development example does not constitute a valid answer for the test image. Runtime failures remain in the file as `p=0.5`, `abstained=true`, with traceback and latency. They must be reported, not dropped from coverage.

## Checkpoints and preservation

`scripts/run_local_vlm.py` requires a new output directory. It creates the protocol, prompt and hashes before model inference; never overwrites an earlier run; fsyncs each completed prediction; and writes `COMMITTED.json` only after all predictions are saved. The receipt includes hashes of both prediction formats, protocol and metadata. Partial files survive a process interruption and must be retained as an incomplete attempt.

Every prediction contains the observation SHA-256, immutable model revision, raw output, score semantics, preprocessing/score/generation/total latency and input token count. Loading latency is recorded separately. Session identity is deliberately withheld from the predictor and must be joined by the evaluator. A placeholder session ID in the prediction file is not an assertion of independence.

Example command from the repository root:

```bash
python scripts/run_local_vlm.py \
  --blind-dir artifacts/iris_pilot/blind \
  --development-dir artifacts/iris_pilot/development \
  --run-dir artifacts/iris_pilot/new_exploratory_run \
  --cache-dir /path/to/official-huggingface-cache \
  --threads 2 --image-edge 512 --max-new-tokens 32 \
  --scoring whitespace_family --purpose exploratory_pilot
```

This command requires the optional local model dependencies and the pinned model already in the cache. It performs no automatic model download. `requirements-vlm.lock` records the tested isolated environment, including CPU Torch wheels; installing those wheels requires the official PyTorch CPU index in addition to the package index. These are optional dependencies, not requirements for the standard-library worker.

For reproduction on an authorized computation host, create an isolated environment and use the exact dependency lock. Do not install these packages on the owner's laptop as part of this project. A standard public-weight download can populate a chosen cache without any LLM API key:

```python
from huggingface_hub import snapshot_download

snapshot_download(
    repo_id="HuggingFaceTB/SmolVLM2-500M-Video-Instruct",
    revision="4cde9d208e19519c36917aa170fffc7e381aa0ad",
    cache_dir="/path/to/official-huggingface-cache",
    allow_patterns=["*.json", "*.txt", "model.safetensors", "README.md"],
    max_workers=2,
)
```

This explicitly downloads about 1 GB of public model files, separate from inference. The test did not require a Hugging Face login or paid route.

## Results and limitations

V1 completed eight of eight observations with zero runtime errors at 2026-12-19 15:31:07 UTC. Its prediction SHA-256 is `29816fc43747ed307c241392f9d1aae82a032858d46779b3768d31a028b47362`. Model loading took 3.77 s; total runtime was 218.4 s; peak RSS was about 2.60 GiB. Median per-trial elapsed time was 26.44 s (range 22.59–29.82 s), including median preprocessing 0.072 s, scoring 11.77 s and separate greedy generation 14.26 s. Each input contained 495 tokens.

V1 raw-format compliance was 0/8. Bare A/B mass was only `2.74e-6`–`3.89e-6`, so its normalized scores are not an appropriate measure of output-label preference. This failure is retained, independently of whatever accuracy the evaluator computes.

The lexicographically first trial was replayed in a fresh identical process. It returned exactly the same `p=0.5609722137451172` and raw text; repeat prediction SHA-256 is `988d0272cb1dea580ef4740dfa2e728d11142b959a6ea1c1ae32f8006f0fd634`. A single exact repeat is a limited determinism check, not an additional physical observation or evidence of cross-hardware reproducibility.

V2 completed all eight predictions at **2026-12-19 15:38:21 UTC**, with zero runtime errors. Its prediction SHA-256 is `0d698f8527d2a4faed42227435e06874be546aeb475ac01d0fd6cb633765e14f`. Unblinding was declared and recorded at 15:38:46 UTC, after verifying the completion receipt and hash. Only then was `scripts/score_iris.py` allowed to join the labels. The predictor did not use evaluator correctness to select token candidates, thresholds, prompts or examples.

| System / condition | Correct | Accuracy | Brier | Interpretation |
|---|---:|---:|---:|---|
| V1 bare-token adapter | 6 / 8 | 75% | 0.2303 | Failed scoring adapter; retained, not accepted as model evidence |
| V2 whitespace-family correction | 4 / 8 | 50% | 0.2565 | Exploratory local baseline; no advantage demonstrated |
| Constant p=0.5 | 4 / 8 | 50% | 0.2500 | Balanced-set reference |
| Native ChatGPT judgments | 8 / 8 | 100% | 0.0225 | Separate blinded pilot; subjective, uncalibrated confidence |

V2 selected class A on every held-out observation. Its normalized B scores ranged from 0.2627 to 0.3789. Allowed A/B family mass was 0.2230–0.3639, substantially larger than v1's bare-token mass; this corrects which output event is measured but does not establish calibrated confidence. Log loss was 0.7038 and ECE 0.2318 on this very small sample. Raw-format compliance remained 0/8; some raw outputs ended mid-explanation under the 32-token cap. Those raw outputs are retained, not interpreted as extra model answers.

V2 loading took 3.71 s; total runtime was 231.2 s, and peak RSS about 2.57 GiB. Median per-trial elapsed time was 28.26 s (range 23.92–31.44 s), with median score-only time 12.83 s and separate greedy generation 15.01 s. These measurements describe this CPU process, not RTX/GTX performance.

The evaluator reports only **two capture setups, confounded with class**, and zero independent human observers. IID binomial p-values are therefore suppressed. Cluster-bootstrap intervals with two clusters are unstable; the native model's degenerate bootstrap interval `[1, 1]` is a resampling artifact and must not be interpreted as certainty about population performance. The source-video background-only control also achieved 8/8, exposing a strong nuisance shortcut in the original recordings. The silhouette transform removes that background, but it does not create independent capture sessions or eliminate all upstream confounding.

The consolidated result is `artifacts/iris_pilot/results.json`. The defensible conclusion is that this local model baseline did not demonstrate an advantage over the balanced-set reference. Native ChatGPT distinguished the eight transformed observations in this pilot, without establishing human superiority, raw-video performance or generalization to new sessions. Future adapter or prompt development requires a new untouched confirmatory set; no threshold is adjusted against these revealed answers.

No human comparison is collected by this runner. Eight observations are a pilot, not a basis for a broad performance or superhuman claim. Recording-session/class confounding, the transformation from physical videos to circles, possible source overlap in model pretraining, and the difference between subjective native-model confidence and A/B token likelihood must remain explicit in any comparison.

## Execution issues retained

- Initial official-model download failed because the isolated environment lacked `socksio`, required by its configured SOCKS transport. Installing that small transport dependency resolved this environment problem. No test predictions or labels were consulted.
- `num2words` was installed as a processor dependency. No Flash Attention or CUDA packages were added.
- Large source-write tool calls were occasionally aborted before dispatch. Smaller atomic writes succeeded; no existing project files were overwritten.
