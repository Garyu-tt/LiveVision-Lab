"""Frozen full-scene resolution/fps/codec tests; no ground-truth labels read."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from livevision.vision import decode_rgb, orange_ball_track, ball_motion_summary

CONDITIONS = [
    {"id": "width320_fps60", "width": 320, "fps": 60},
    {"id": "width160_fps60", "width": 160, "fps": 60},
    {"id": "width80_fps60", "width": 80, "fps": 60},
    {"id": "width320_fps30", "width": 320, "fps": 30},
    {"id": "width320_fps15", "width": 320, "fps": 15},
    {"id": "width320_fps60_crf18", "width": 320, "fps": 60, "crf": 18},
    {"id": "width320_fps60_crf38", "width": 320, "fps": 60, "crf": 38}]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)


def encode_decode(frames, path, crf):
    h, w = frames.shape[1:3]
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "1",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "60",
        "-i", "pipe:0", "-an", "-c:v", "libx264", "-threads", "1", "-preset", "medium",
        "-crf", str(crf), "-pix_fmt", "yuv420p", "-map_metadata", "-1", str(path)],
        input=frames.tobytes(), check=True, capture_output=True, timeout=120)
    decoded, _ = decode_rgb(path, fps=60, width=w, max_seconds=8)
    return decoded, path.stat().st_size


def run(manifest_path, out):
    manifest = json.loads(manifest_path.read_text())
    config = json.loads((out / "model_frozen.json").read_text())
    protocol = json.loads((out / "protocol_frozen.json").read_text())
    vision = Path(__file__).resolve().parents[1] / "livevision/vision.py"
    if sha(vision) != protocol["vision_source_sha256"]:
        raise ValueError("Frozen vision source changed")
    ablation = out / "ablation"
    ablation.mkdir(exist_ok=True)
    frozen_path = ablation / "protocol.json"
    frozen = {"experiment": "IRIS-P01 source video stress test",
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(), "conditions": CONDITIONS,
        "source_manifest_sha256": sha(manifest_path), "vision_source_sha256": sha(vision),
        "ablation_source_sha256": sha(__file__), "model_sha256": sha(out / "model_frozen.json"),
        "fit_window_seconds": 0.05,
        "rule": "Log-radius slope from samples in first 50 ms; fewer than 2 samples => abstain p=.5. Same frozen development threshold; no retuning.",
        "scope": "Full-scene real decoded pixels, resized/decimated. Codec adds H264 generation after 320px RGB decode.",
        "limitation": "15fps failure limits this fixed 50ms estimator, not physical inference generally.",
        "independent_units": 8, "conditions_are_repeated_measurements": True}
    if frozen_path.exists():
        old = json.loads(frozen_path.read_text())
        for key in ("source_manifest_sha256", "vision_source_sha256", "ablation_source_sha256", "model_sha256"):
            if old[key] != frozen[key]:
                raise ValueError("Cannot resume an altered frozen ablation")
    else:
        save(frozen_path, frozen)
    result_path = ablation / "predictions.json"
    rows = json.loads(result_path.read_text()) if result_path.exists() else []
    completed = {(x["condition"], x["trial_id"]) for x in rows}
    for item in manifest:
        trial = item["trial_id"]
        if all((c["id"], trial) in completed for c in CONDITIONS):
            continue
        source = Path(item["path"])
        if sha(source) != item["sha256"]:
            raise ValueError("Source content changed")
        started = time.monotonic()
        frames, _ = decode_rgb(source, width=320, fps=60, max_seconds=8)
        decode_ms = (time.monotonic()-started)*1000
        for condition in CONDITIONS:
            if (condition["id"], trial) in completed:
                continue
            begin = time.monotonic()
            row = {"trial_id": trial, "condition": condition["id"], "p": .5,
                   "abstain": False, "source_decode_ms": decode_ms}
            try:
                transformed = frames[::60//condition["fps"]]
                if condition["width"] != 320:
                    w = condition["width"]
                    h = round(frames.shape[1]*w/320)
                    transformed = np.stack([np.asarray(Image.fromarray(f).resize((w,h), Image.Resampling.BILINEAR)) for f in transformed])
                if "crf" in condition:
                    with tempfile.TemporaryDirectory(prefix="livevision-codec-") as temp:
                        transformed, size = encode_decode(transformed, Path(temp)/"clip.mp4", condition["crf"])
                    row["encoded_bytes"] = size
                track = orange_ball_track(transformed)
                window = max(4, round(.25*condition["fps"])+1)
                summary = ball_motion_summary(track, condition["fps"], window_frames=window)
                ratios = np.asarray(summary["window_radius_ratio"])
                times = np.arange(len(ratios))/condition["fps"]
                use = times <= .05000001
                row["fit_samples"] = int(use.sum())
                if use.sum() < 2:
                    row.update({"abstain": True, "error": "insufficient_samples_in_frozen50ms_window"})
                else:
                    value = -float(np.polyfit(times[use], np.log(ratios[use]), 1)[0])
                    row["feature"] = value
                    means = config["class_means"]
                    row["p"] = .75 if abs(value-means[1]) < abs(value-means[0]) else .25
            except Exception as exc:
                row.update({"abstain": True, "error": str(exc)})
            row["condition_processing_ms"] = (time.monotonic()-begin)*1000
            row["latency_ms"] = row["source_decode_ms"] + row["condition_processing_ms"]
            rows.append(row)
            completed.add((row["condition"], trial))
            save(result_path, rows)
        print("ablation_checkpoint", trial, len(rows), flush=True)
    save(ablation / "prediction_commitment.json", {"sha256": sha(result_path),
         "n_predictions": len(rows), "labels_read": False})
    print("ablation_predictions_frozen", len(rows), sha(result_path), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    run(a.manifest.resolve(), a.output.resolve())
