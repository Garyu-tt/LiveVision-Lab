#!/usr/bin/env python3
"""Commit local SmolVLM predictions without opening the evaluator's labels.

Run once in a new output directory. Inference errors remain in the prediction
file as p=0.5 abstentions; interrupted runs retain fsynced partial predictions.
No input from the sibling private/ directory is opened.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import resource
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from livevision.reasoning import (MODEL_ID, MODEL_REVISION, TASK_PROMPT,
                                 LocalSmolVLM, package_versions, sha256_file)


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def exclusive_json(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blind-dir", type=Path, required=True)
    parser.add_argument("--development-dir", type=Path, required=True)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--revision", default=MODEL_REVISION)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--seed", type=int, default=20261219)
    parser.add_argument("--max-new-tokens", type=int, default=32)
    parser.add_argument("--image-edge", type=int, default=512)
    parser.add_argument("--scoring", choices=["bare_token", "whitespace_family"], default="whitespace_family")
    parser.add_argument("--purpose", default="exploratory_pilot")
    args = parser.parse_args()
    blind_dir = args.blind_dir.resolve(strict=True)
    dev_dir = args.development_dir.resolve(strict=True)
    if "private" in blind_dir.parts or "private" in dev_dir.parts:
        raise ValueError("The predictor may not read an evaluator's private directory")
    observations = sorted(blind_dir.glob("*.png"))
    if not observations:
        raise ValueError("No blinded PNG observations found")
    if any(not p.stem.isalnum() for p in observations):
        raise ValueError("Test image names must contain opaque alphanumeric trial IDs")
    development = [
        (dev_dir / "development_50_01.png", "A"),
        (dev_dir / "development_150_01.png", "B"),
        (dev_dir / "development_50_02.png", "A"),
        (dev_dir / "development_150_02.png", "B"),
    ]
    for path, _ in development:
        if not path.is_file():
            raise FileNotFoundError(path)
    run_dir = args.run_dir.resolve()
    run_dir.mkdir(parents=True, exist_ok=False)
    with (run_dir / "prompt.txt").open("x", encoding="utf-8") as handle:
        handle.write(TASK_PROMPT)
        handle.flush()
        os.fsync(handle.fileno())
    protocol = {
        "created_at": now(), "model_id": MODEL_ID, "model_revision": args.revision,
        "purpose": args.purpose,
        "prompt": TASK_PROMPT,
        "prompt_sha256": hashlib.sha256(TASK_PROMPT.encode()).hexdigest(),
        "versions": package_versions(), "device": "cpu", "dtype": "float32",
        "seed": args.seed, "threads": args.threads,
        "max_new_tokens": args.max_new_tokens, "do_sample": False,
        "image_longest_edge": args.image_edge, "do_image_splitting": False,
        "scoring": args.scoring,
        "candidate_family_rule": "all single tokens decoding to A or B after whitespace strip" if args.scoring == "whitespace_family" else "bare A/B token IDs",
        "labels": {"A": "0.50m", "B": "1.50m", "p": "P(B|A_or_B)"},
        "error_policy": "Record p=0.5, abstained=true; do not silently drop trials",
        "development": [{"filename": p.name, "label": label, "sha256": sha256_file(p)}
                        for p, label in development],
        "observations": [{"trial_id": p.stem, "filename": p.name, "sha256": sha256_file(p)}
                         for p in observations],
        "predictor_code_sha256": sha256_file(Path(__file__).resolve().parents[1] / "livevision/reasoning.py"),
        "runner_code_sha256": sha256_file(__file__),
        "heldout_labels_read": False,
        "notes": ["Derived physical observations, not raw video and not a physics simulation.",
                  "Eight-trial pilot cannot establish superhuman performance.",
                  "Four development contact sheets are shown for every test trial."],
    }
    exclusive_json(run_dir / "protocol.json", protocol)
    sources = run_dir / "source"
    sources.mkdir()
    for source in (Path(__file__), Path(__file__).resolve().parents[1] / "livevision/reasoning.py"):
        with (sources / source.name).open("xb") as handle:
            handle.write(source.read_bytes())
            handle.flush()
            os.fsync(handle.fileno())
    start = time.perf_counter()
    try:
        model = LocalSmolVLM(cache_dir=args.cache_dir, revision=args.revision,
                             threads=args.threads, seed=args.seed,
                             max_new_tokens=args.max_new_tokens,
                             image_edge=args.image_edge, scoring=args.scoring)
    except Exception as exc:
        exclusive_json(run_dir / "load_failure.json", {
            "created_at": now(), "error": f"{type(exc).__name__}: {exc}",
            "traceback": traceback.format_exc(), "versions": package_versions(),
        })
        raise
    exclusive_json(run_dir / "model_metadata.json", model.metadata())
    print(json.dumps({"event": "model_loaded", "load_latency_ms": model.load_latency_ms}), flush=True)
    predictions = []
    with (run_dir / "predictions.jsonl").open("x", encoding="utf-8") as handle:
        for path in observations:
            trial_started = time.perf_counter()
            item = {"trial_id": path.stem, "session_id": "withheld_for_evaluator",
                    "image_sha256": sha256_file(path), "model_revision": args.revision,
                    "created_at": now()}
            try:
                item.update(model.predict(path, development))
            except Exception as exc:
                item.update({"p": 0.5, "prediction": 1, "choice": None,
                             "abstained": True, "raw_output": None,
                             "error": f"{type(exc).__name__}: {exc}",
                             "traceback": traceback.format_exc(),
                             "latency_ms": (time.perf_counter() - trial_started) * 1000})
            handle.write(json.dumps(item, ensure_ascii=False, allow_nan=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
            predictions.append(item)
            print(json.dumps({"event": "prediction_committed", "trial_id": path.stem,
                              "p": item["p"], "raw_output": item.get("raw_output"),
                              "abstained": item["abstained"],
                              "latency_ms": item["latency_ms"]}), flush=True)
    exclusive_json(run_dir / "predictions.json", predictions)
    receipt = {
        "committed_at": now(), "n_trials": len(predictions),
        "n_errors": sum(bool(p.get("error")) for p in predictions),
        "predictions_json_sha256": sha256_file(run_dir / "predictions.json"),
        "predictions_jsonl_sha256": sha256_file(run_dir / "predictions.jsonl"),
        "protocol_sha256": sha256_file(run_dir / "protocol.json"),
        "model_metadata_sha256": sha256_file(run_dir / "model_metadata.json"),
        "total_runtime_ms": (time.perf_counter() - start) * 1000,
        "max_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "heldout_labels_read": False,
        "score_semantics": "relative AB token likelihood; not calibrated confidence",
    }
    exclusive_json(run_dir / "COMMITTED.json", receipt)
    print(json.dumps({"event": "run_committed", **receipt}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
