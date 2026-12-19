"""Prepare a frozen, blind, small real-video pilot from licensed IRIS data.

Run once to freeze development choices and generate heldout stimuli. Ground
truth and feature values remain in private/ until predictions are committed.
This process separation is procedural blinding, not an access-control boundary.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time
import uuid

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from livevision.vision import (ball_motion_summary, canonical_ball_frames,
                               decode_rgb, orange_ball_track)

REVISION = "d880e23bdd462f9f64e09fada43d250ac309cfa2"
DEV = ("01", "02")
TEST = ("03", "06", "08", "10")


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)


def sheet(frames, title, path):
    side = frames.shape[1]
    im = Image.new("RGB", (side * 4, (side + 28) * 4 + 40), (18, 22, 29))
    draw = ImageDraw.Draw(im)
    draw.text((10, 12), title, fill=(230, 235, 244))
    for i, frame in enumerate(frames):
        x, y = (i % 4) * side, 40 + (i // 4) * (side + 28)
        im.paste(Image.fromarray(frame), (x, y))
        draw.text((x + 8, y + side + 5), f"{i / 60 * 1000:.1f} ms", fill=(160, 177, 200))
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def observe(path, cache=None):
    begin = time.monotonic()
    if cache is not None and cache.exists():
        with np.load(cache) as z:
            frames = z["frames"].copy()
        metadata = {"sample_fps": 60, "sample_width": 320,
                    "sample_height": frames.shape[1], "cached_development_decode": True}
    else:
        frames, metadata = decode_rgb(path, fps=60, width=320, max_seconds=8)
    track = orange_ball_track(frames)
    summary = ball_motion_summary(track, 60)
    canonical = canonical_ball_frames(frames, track, summary)
    # Background-only first-frame mean removes a generous disk around the ball.
    yy, xx = np.mgrid[:frames.shape[1], :frames.shape[2]]
    cx, cy = track["center"][0]
    background = np.hypot(xx-cx, yy-cy) > 1.4 * track["radius"][0]
    mean_background = float(frames[0][background].mean() / 255) if background.any() else 0.0
    return canonical, {"summary": summary, "metadata": metadata,
                       "background_first_frame_mean": mean_background,
                       "preprocessing_latency_s": time.monotonic() - begin}


def prepare(source, out):
    source, out = source.resolve(), out.resolve()
    private = out / "private"
    private.mkdir(parents=True, exist_ok=True)
    private.chmod(0o700)
    (out / "blind_static").mkdir(parents=True, exist_ok=True)
    protocol_path = out / "protocol_frozen.json"
    if protocol_path.exists():
        raise FileExistsError("Protocol already frozen; do not silently regenerate a blind experiment")
    manifest = json.loads((source / "download_manifest.json").read_text())
    if manifest["revision"] != REVISION:
        raise ValueError("Wrong dataset revision")
    files = {f["path"]: f for f in manifest["files"]}
    # Development videos only, before any heldout media decode.
    development = []
    for height in (50, 150):
        for take in DEV:
            rel = f"Dropping_ball/drop_{height}/{take}.mp4"
            item = files[rel]
            path = source / "media" / rel
            if sha(path) != item["lfs"]["oid"]:
                raise ValueError("Source hash mismatch")
            canonical, measured = observe(path, source / f"dev_drop_{height}_{take}.npz")
            trial = f"development_{height}_{take}"
            sheet(canonical, f"Development: release height {height/100:.1f} m; derived motion", out / "development" / f"{trial}.png")
            development.append({"trial_id": trial, "y_true": int(height == 150), **measured})
    save(out / "development" / "observations.json", development)
    feature = "window_initial_contraction_per_s"
    means = [float(np.mean([x["summary"][feature] for x in development if x["y_true"] == y])) for y in (0, 1)]
    static_means = [float(np.mean([x["summary"]["reference_radius_px"] for x in development if x["y_true"] == y])) for y in (0, 1)]
    bg_means = [float(np.mean([x["background_first_frame_mean"] for x in development if x["y_true"] == y])) for y in (0, 1)]
    config = {"feature": feature, "class_means": means, "threshold": sum(means)/2,
              "positive_above_threshold": means[1] > means[0],
              "probabilities": [0.25, 0.75], "calibrated": False,
              "raw_static_reference_radius_class_means": static_means,
              "raw_background_class_means": bg_means,
              "decode_width": 320, "decode_fps": 60, "radius_crossing": 1.15,
              "visible_frames": 16, "visible_duration_s": 0.25,
              "first_frame_radius_px": 38, "silhouette_side": 192,
              "split": {"development_takes": list(DEV), "heldout_takes": list(TEST)},
              "failure_policy": "Retain every selected trial; failed preprocessing produces p=0.5 and error record",
              "primary_unit": "source clip, not frame or derivative",
              "controls": ["raw_static_late_radius", "raw_background_mean", "frozen_motion", "shuffled_motion", "normalized_first_frame"],
              "limitations": ["Exploratory retrospective pilot, two class-confounded capture setups", "Late observed radius used offline for normalization", "Silhouette is a measured derived representation, not raw video", "Tiny heldout n=8; no human baseline", "No superhuman or causal hidden-height conclusion"]}
    save(out / "model_frozen.json", config)
    mapping = []
    for height in (50, 150):
        for take in TEST:
            mapping.append({"trial_id": uuid.uuid4().hex[:12], "y_true": int(height == 150),
                            "source": f"Dropping_ball/drop_{height}/{take}.mp4",
                            "session_id": f"iris_setup_{height}", "take": take})
    mapping.sort(key=lambda x: x["trial_id"])
    save(private / "ground_truth.json", mapping)
    (private / "ground_truth.json").chmod(0o600)
    opaque = private / "opaque_sources"
    opaque.mkdir(exist_ok=True)
    opaque_manifest = []
    for row in mapping:
        target = opaque / (row["trial_id"] + ".mp4")
        original = source / "media" / row["source"]
        if not target.exists():
            try:
                os.link(original, target)
            except OSError:
                shutil.copy2(original, target)
        opaque_manifest.append({"trial_id": row["trial_id"], "path": str(target),
                                "sha256": files[row["source"]]["lfs"]["oid"]})
    save(private / "opaque_media_manifest.json", opaque_manifest)
    protocol = {"experiment_id": "IRIS-P01", "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
                "dataset": "rasulkhanbayov/IRIS", "revision": REVISION,
                "license": "CC-BY-NC-4.0", "config_sha256": sha(out / "model_frozen.json"),
                "vision_source_sha256": sha(Path(__file__).resolve().parents[1] / "livevision" / "vision.py"),
                "preparation_source_sha256": sha(__file__),
                "truth_commitment_sha256": sha(private / "ground_truth.json"),
                "heldout_media_decoded_at_freeze": False,
                "truth_security": "Procedural blinding; same OS user could read private directory", "config": config}
    save(protocol_path, protocol)
    print("protocol_frozen", protocol["config_sha256"], flush=True)
    public = []
    measured_rows = []
    initial_hashes = []
    for row in mapping:
        trial = row["trial_id"]
        item = files[row["source"]]
        path = source / "media" / row["source"]
        if sha(path) != item["lfs"]["oid"]:
            raise ValueError("Source hash mismatch")
        try:
            canonical, measured = observe(path)
            sheet(canonical, f"Blind trial {trial}; derived physical motion; 60 fps", out / "blind" / f"{trial}.png")
            np.savez_compressed(out / "blind" / f"{trial}.npz", frames=canonical, fps=60)
            Image.fromarray(canonical[0]).save(out / "blind_static" / f"{trial}.png")
            initial_hashes.append(hashlib.sha256(canonical[0].tobytes()).hexdigest())
            public.append({"trial_id": trial, "contact_sheet": f"{trial}.png", "status": "ready"})
            measured_rows.append({"trial_id": trial, "source_sha256": item["lfs"]["oid"], **measured})
        except Exception as exc:
            public.append({"trial_id": trial, "status": "failed", "error": str(exc)})
            measured_rows.append({"trial_id": trial, "source_sha256": item["lfs"]["oid"], "error": str(exc)})
        save(private / "measured_observations.json", measured_rows)
        save(out / "blind" / "manifest.json", public)
        print("prepared", trial, public[-1]["status"], flush=True)
    save(out / "blind_static" / "audit.json", {"first_frame_sha256_unique_count": len(set(initial_hashes)),
         "ready_trials": len(initial_hashes), "interpretation": "All equal canonical first frames must have identical bytes"})
    prompt = {"task": "Classify hidden release height: p is probability of 1.50 m rather than 0.50 m.",
              "stimulus": "A 4x4 time-ordered contact sheet, left-to-right then top-to-bottom, 16 samples at 60 fps. Circles are ball radii measured from real video, centered and scaled to identical initial radius. Background and texture removed. This is a derived observation, not raw physical video.",
              "development": "Four labeled development sheets are available separately. No fitting or prompt edits after heldout prediction.",
              "required_output": [{"trial_id": "opaque id", "p": "0..1", "reason": "brief observation"}],
              "notes": "Commit all predictions to a JSON file and record its SHA-256 before opening private/. No claim of human comparison; confidence is uncalibrated."}
    save(out / "blind" / "prompt.json", prompt)
    print("blind_ready", out / "blind", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    prepare(args.source, args.output)
