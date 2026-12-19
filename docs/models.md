# Local model candidates and execution policy

Research snapshot: 2026-12-19. These are candidates, not claimed benchmark wins.
Root inventory has confirmed an RTX 3050 Laptop GPU with 4 GB VRAM and a CPU
host with about 16 GB RAM. GTX 1050/P106-100 availability must be measured on
the actual machines; GPU model names alone do not prove an execution target.

## First candidates

| Candidate | Verified properties | Intended role | Limits |
|---|---|---|---|
| NumPy + FFmpeg tracking | No language model or cloud requests; deterministic preprocessing and geometric measurements | Always-available CPU baseline, dataset QC, queue work | A specialized detector can fail outside its color/geometry assumptions |
| HuggingFaceTB/SmolVLM2-500M-Video-Instruct | Apache-2.0; image, multi-image and video inputs; official card reports 1.8 GB GPU RAM for its video inference setup | First small local VLM for RTX 3050 | That memory number is an author measurement, not a guarantee for every frame count or resolution; accuracy on our task unknown |
| HuggingFaceTB/SmolVLM2-256M-Video-Instruct | Apache-2.0; image, multi-image and video inputs | Lower-resource fallback and comparison | Smaller is not evidence of adequate temporal perception |
| Qwen/Qwen3-VL-2B-Instruct-GGUF | Apache-2.0; official GGUF language files in F16/Q8_0/Q4_K_M and separate vision projector in F16/Q8_0 | More capable second candidate after memory qualification | Language file size is not total RAM/VRAM; projector, activations, image tokens and KV cache also count |

Primary sources:

- [SmolVLM2 500M official model card](https://huggingface.co/HuggingFaceTB/SmolVLM2-500M-Video-Instruct)
- [SmolVLM2 256M official model card](https://huggingface.co/HuggingFaceTB/SmolVLM2-256M-Video-Instruct)
- [SmolVLM2 project announcement and benchmarks](https://huggingface.co/blog/smolvlm2)
- [Qwen3-VL 2B official GGUF model card](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF)
- [llama.cpp multimodal documentation](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal.md)

For reproducibility, record the resolved model commit, SHA-256 of every weight
and projector file, runtime commit/version, backend, prompt, frame selection,
image dimensions, seeds, generation settings, peak resident memory, peak VRAM,
and cold/warm latency separately. Pin actual commits after a model is selected;
do not describe an unexecuted candidate as installed or validated.

## GPU compatibility

NVIDIA lists GTX 1050 in compute capability 6.1 (Pascal). CUDA 13 removed offline
compilation and library support for Maxwell, Pascal and Volta; the CUDA 12.x
series remains the build route for those architectures. A recent driver's
`nvidia-smi` CUDA version does not prove that a given PyTorch binary contains
Pascal kernels. Inspect supported architectures and run a minimal tensor and
image-forward smoke test before queueing long jobs. Do not upgrade a working
driver or CUDA installation for this prototype.

Sources:

- [NVIDIA legacy compute capabilities](https://developer.nvidia.com/cuda/gpus/legacy)
- [CUDA 13 release notes, deprecated architectures](https://docs.nvidia.com/cuda/archive/13.0.0/cuda-toolkit-release-notes/)
- [NVIDIA toolkit, driver and architecture matrix](https://docs.nvidia.com/datacenter/tesla/drivers/latest/cuda-toolkit-driver-and-architecture-matrix.html)
- [llama.cpp CUDA build documentation](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md)

For the RTX 3050 4 GB, begin with a small frame budget, batch size one and a short
output. SmolVLM2's 1.8 GB author estimate is encouraging but must be measured.
For Qwen GGUF, CPU execution or partial offload is a fallback if the complete
multimodal working set does not fit. Do not select FP8 or BF16 as a universal
format across these GPUs. A CPU baseline avoids dependence on their kernels.

## Standard ChatGPT use

The lead researcher can inspect anonymized images/contact sheets in this chat
and commit predictions before the evaluation process reveals labels. That is
a native assistant comparison, not a paid LLM API, hidden browser automation,
or a persistent copy of this model. While the chat is inactive, local workers
execute only installed algorithms and explicitly queued local model jobs.
The comparison reports the actual input representation: a contact sheet is
not the same stimulus as native high-frame-rate video.

All material must be owned or licensed for this research. Downloading open
weights does not authorize running paid hosted inference endpoints. No paid
service or external LLM API is needed by the prototype.

## Evaluation before promotion

Use the same frozen blind observations for each model and each human observer.
Keep raw prose and the parsed probability; reject malformed output rather than
inventing confidence. Self-reported confidence is an uncalibrated forecast until
heldout Brier/log-loss/calibration tests support it. Maintain invalid-output and
abstention rates. Use frozen-frame, background-only and frame-order controls.
An apparent success on a public dataset can reflect pretraining contamination;
new privately captured, independently labeled physical sessions are the final
test. No result here establishes superhuman perception without actual human data.
