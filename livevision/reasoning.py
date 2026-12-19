"""Optional local VLM adapter; no external LLM API or remote Python code.

Conditional A/B token likelihoods are NOT calibrated physical probabilities.
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import math
import platform
import random
import re
import time
from pathlib import Path
from typing import Any, Sequence

MODEL_ID = "HuggingFaceTB/SmolVLM2-500M-Video-Instruct"
MODEL_REVISION = "4cde9d208e19519c36917aa170fffc7e381aa0ad"
TASK_PROMPT = (
    "Each image is a contact sheet of 16 frames sampled at 60 fps, arranged "
    "left to right then top to bottom. Circles show the measured apparent "
    "radius of a real falling ball. Position and texture were removed and "
    "the first-frame radius was normalized to be identical. Four development "
    "examples are labeled. For the final unlabeled sheet, infer the hidden "
    "release height from the change over time. Class A means 0.50 m; class B "
    "means 1.50 m. Answer with exactly A or B."
)


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def package_versions() -> dict[str, str]:
    result = {"python": platform.python_version()}
    for package in ("torch", "torchvision", "transformers", "huggingface_hub",
                    "tokenizers", "safetensors", "Pillow", "numpy"):
        try:
            result[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            result[package] = "not_installed"
    return result


class LocalSmolVLM:
    """Pinned CPU model; all files must already exist in the local cache.

    The label score normalizes probability mass over disjoint A/B token
    families, a conditional relative likelihood with no task calibration.
    """

    def __init__(self, *, cache_dir: str | Path, revision: str = MODEL_REVISION,
                 threads: int = 2, seed: int = 20261219,
                 max_new_tokens: int = 32, image_edge: int = 512,
                 scoring: str = "whitespace_family",
                 prompt: str = TASK_PROMPT) -> None:
        if not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise ValueError("An immutable 40-character model commit is required")
        if threads not in (1, 2, 4):
            raise ValueError("Use 1, 2 or 4 CPU threads")
        if not 1 <= max_new_tokens <= 32:
            raise ValueError("max_new_tokens must be in [1, 32]")
        if image_edge not in (384, 512, 768):
            raise ValueError("image_edge must be explicitly 384, 512 or 768")
        if scoring not in ("bare_token", "whitespace_family"):
            raise ValueError("Unknown candidate scoring strategy")
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor

        self.torch = torch
        self.revision = revision
        self.seed = seed
        self.threads = threads
        self.image_edge = image_edge
        self.max_new_tokens = max_new_tokens
        self.prompt = prompt
        self.scoring = scoring
        random.seed(seed)
        torch.manual_seed(seed)
        torch.set_num_threads(threads)
        torch.set_num_interop_threads(1)
        torch.use_deterministic_algorithms(True)
        started = time.perf_counter()
        self.processor = AutoProcessor.from_pretrained(
            MODEL_ID, revision=revision, cache_dir=str(cache_dir),
            local_files_only=True, trust_remote_code=False,
        )
        self.model = AutoModelForImageTextToText.from_pretrained(
            MODEL_ID, revision=revision, cache_dir=str(cache_dir),
            local_files_only=True, trust_remote_code=False,
            dtype=torch.float32, attn_implementation="sdpa",
        ).to("cpu").eval()
        self.load_latency_ms = (time.perf_counter() - started) * 1000
        self.bare_ids = {
            letter: self.processor.tokenizer.encode(letter, add_special_tokens=False)
            for letter in ("A", "B")
        }
        if any(len(ids) != 1 for ids in self.bare_ids.values()):
            raise ValueError("Bare A/B must be single tokens for the diagnostic")
        if scoring == "bare_token":
            self.candidate_ids = self.bare_ids
        else:
            # Whitespace may be part of a BPE token, not a separate token.
            self.candidate_ids = {"A": [], "B": []}
            for token_id in sorted(set(self.processor.tokenizer.get_vocab().values())):
                decoded = self.processor.tokenizer.decode([token_id])
                if decoded.strip() in self.candidate_ids:
                    self.candidate_ids[decoded.strip()].append(token_id)
        if any(not ids for ids in self.candidate_ids.values()):
            raise ValueError("A/B token family is empty")
        if set(self.candidate_ids["A"]) & set(self.candidate_ids["B"]):
            raise ValueError("A/B candidate token collision")

    def metadata(self) -> dict[str, Any]:
        return {
            "model_id": MODEL_ID, "model_revision": self.revision,
            "versions": package_versions(), "device": "cpu", "dtype": "float32",
            "attention": "sdpa", "threads": self.threads, "interop_threads": 1,
            "seed": self.seed, "deterministic_algorithms": True,
            "max_new_tokens": self.max_new_tokens, "do_sample": False,
            "image_longest_edge": self.image_edge, "do_image_splitting": False,
            "load_latency_ms": self.load_latency_ms,
            "candidate_token_ids": self.candidate_ids,
            "candidate_token_texts": {
                letter: [self.processor.tokenizer.decode([i]) for i in ids]
                for letter, ids in self.candidate_ids.items()
            },
            "scoring_strategy": self.scoring,
            "score_semantics": "P(next token in B family | next token in A or B families, prompt, images); uncalibrated",
            "label_mapping": {"A": "release_height_0.50m", "B": "release_height_1.50m"},
            "prompt": self.prompt,
            "prompt_sha256": hashlib.sha256(self.prompt.encode()).hexdigest(),
            "remote_code": False, "external_llm_api": False,
        }

    def predict(self, image: str | Path,
                development: Sequence[tuple[str | Path, str]]) -> dict[str, Any]:
        from PIL import Image

        if len(development) != 4:
            raise ValueError("This pilot requires four development examples")
        if any(label not in ("A", "B") for _, label in development):
            raise ValueError("Development labels must be A or B")
        started = time.perf_counter()
        content = [{"type": "text", "text": self.prompt}]
        images = []
        for index, (path, label) in enumerate(development, start=1):
            content.extend([
                {"type": "text", "text": f"Development example {index}: class {label}."},
                {"type": "image"},
            ])
            with Image.open(path) as source:
                images.append(source.convert("RGB"))
        content.extend([
            {"type": "text", "text": "Final unlabeled test example. Answer A or B:"},
            {"type": "image"},
        ])
        with Image.open(image) as source:
            images.append(source.convert("RGB"))
        messages = [{"role": "user", "content": content}]
        text = self.processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True,
        )
        inputs = self.processor(
            text=text, images=images, return_tensors="pt",
            do_image_splitting=False, size={"longest_edge": self.image_edge},
        )
        preprocess_ms = (time.perf_counter() - started) * 1000
        token_count = int(inputs["input_ids"].shape[-1])
        inference_started = time.perf_counter()
        with self.torch.inference_mode():
            output = self.model(**inputs, logits_to_keep=1)
            logits = output.logits[0, -1].float()
            a_id, b_id = self.bare_ids["A"][0], self.bare_ids["B"][0]
            ab_logits = self.torch.stack([
                self.torch.logsumexp(logits[self.candidate_ids[letter]], dim=0)
                for letter in ("A", "B")
            ])
            conditional = self.torch.softmax(ab_logits, dim=-1)
            p = float(conditional[1])
            vocab_log_probs = self.torch.log_softmax(logits, dim=-1)
            top_values, top_ids = self.torch.topk(vocab_log_probs, 5)
            raw_scores = {
                "logit_A": float(logits[a_id]), "logit_B": float(logits[b_id]),
                "log_score_A_family": float(ab_logits[0]),
                "log_score_B_family": float(ab_logits[1]),
                "scoring_strategy": self.scoring,
                "log_probability_A_full_vocab": float(vocab_log_probs[a_id]),
                "log_probability_B_full_vocab": float(vocab_log_probs[b_id]),
                "combined_AB_probability_full_vocab": float(
                    vocab_log_probs[self.candidate_ids["A"] + self.candidate_ids["B"]].exp().sum()
                ),
                "bare_AB_probability_full_vocab": float(vocab_log_probs[[a_id, b_id]].exp().sum()),
                "top_next_tokens": [
                    {"token_id": int(token),
                     "text": self.processor.tokenizer.decode([int(token)]),
                     "probability": math.exp(float(log_p))}
                    for token, log_p in zip(top_ids, top_values)
                ],
            }
            del output
        score_ms = (time.perf_counter() - inference_started) * 1000
        generation_started = time.perf_counter()
        with self.torch.inference_mode():
            generated = self.model.generate(
                **inputs, do_sample=False, max_new_tokens=self.max_new_tokens,
                use_cache=True,
            )
        raw_output = self.processor.tokenizer.decode(
            generated[0, token_count:], skip_special_tokens=True,
        )
        generation_ms = (time.perf_counter() - generation_started) * 1000
        if not math.isfinite(p):
            raise ValueError("Nonfinite model likelihood")
        return {
            "p": p, "prediction": int(p >= 0.5),
            "choice": "B" if p >= 0.5 else "A", "abstained": False,
            "raw_output": raw_output, "raw_output_is_strict_AB": raw_output.strip() in ("A", "B"),
            "score_semantics": "uncalibrated_AB_token_family_conditional_likelihood",
            "latency_ms": (time.perf_counter() - started) * 1000,
            "preprocess_ms": preprocess_ms, "score_ms": score_ms,
            "generation_ms": generation_ms, "input_tokens": token_count,
            "rendered_prompt_sha256": hashlib.sha256(text.encode()).hexdigest(),
            **raw_scores,
        }
