"""CPU local vision primitives. NumPy/Pillow and ffmpeg/ffprobe only.

These are transparent experimental baselines. Detection quality is not a
probability that a hypothesis is true. Predictors never inspect path labels.
"""
from __future__ import annotations
import json
import math
from pathlib import Path
import subprocess
from typing import Any
import numpy as np


def _local_media_path(path: str | Path) -> Path:
    """Reject URLs and playlists before invoking media parsers."""
    try:
        candidate = Path(path).resolve(strict=True)
    except (OSError, ValueError):
        raise ValueError("An existing local video file is required") from None
    extensions = {".mp4", ".m4v", ".mov", ".mkv", ".avi", ".webm", ".mpg", ".mpeg"}
    if not candidate.is_file() or candidate.suffix.lower() not in extensions:
        raise ValueError("Expected a local regular video file, not a playlist")
    return candidate


def probe_video(path: str | Path, timeout: float = 30) -> dict[str, Any]:
    path = _local_media_path(path)
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,avg_frame_rate,duration,nb_frames,codec_name", "-of", "json", str(path)],
        check=True, capture_output=True, timeout=timeout)
    stream = json.loads(result.stdout)["streams"][0]
    num, den = stream["avg_frame_rate"].split("/")
    return {"width": int(stream["width"]), "height": int(stream["height"]),
            "fps": float(num) / float(den), "duration_s": float(stream.get("duration", 0)),
            "nb_frames": int(stream.get("nb_frames", 0)), "codec": stream["codec_name"]}


def decode_rgb(path: str | Path, *, fps: float = 60, width: int = 320,
               max_seconds: float = 8, timeout: float = 120) -> tuple[np.ndarray, dict[str, Any]]:
    """Decode a bounded prefix. Metadata is returned separately from pixels."""
    if not (0 < fps <= 240 and 16 <= width <= 4096 and 0 < max_seconds <= 600):
        raise ValueError("Invalid decode bounds")
    path = _local_media_path(path)
    metadata = probe_video(path)
    height = max(2, round(metadata["height"] / metadata["width"] * width / 2) * 2)
    expected_bytes = math.ceil(fps * max_seconds + 1) * width * height * 3
    if expected_bytes > 1_000_000_000:
        raise ValueError("Requested decode exceeds 1 GB memory bound")
    result = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-threads", "1", "-protocol_whitelist", "file,pipe", "-i", str(path),
         "-t", str(max_seconds), "-vf", f"fps={fps},scale={width}:{height}",
         "-an", "-sn", "-dn", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"],
        check=True, capture_output=True, timeout=timeout)
    frame_bytes = width * height * 3
    if len(result.stdout) % frame_bytes or len(result.stdout) > expected_bytes:
        raise ValueError("Unexpected raw-video byte count")
    frames = np.frombuffer(result.stdout, dtype=np.uint8).reshape((-1, height, width, 3))
    if len(frames) < 2:
        raise ValueError("At least two video frames are required")
    return frames, {**metadata, "sample_fps": fps, "sample_width": width,
                    "sample_height": height, "sample_frames": len(frames)}


def orange_ball_track(frames: np.ndarray) -> dict[str, np.ndarray]:
    """Fixed color tracker. Percentile box rejects isolated compression specks."""
    if frames.ndim != 4 or frames.shape[-1] != 3:
        raise ValueError("Expected N x H x W x 3 RGB frames")
    centers, radii, areas = [], [], []
    for frame in frames:
        rgb = frame.astype(np.float32)
        red, green, blue = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        mask = (red > 100) & (green > 45) & (red > 1.10 * green) & (blue < 0.62 * green)
        yy, xx = np.where(mask)
        if len(xx) < 20:
            centers.append((float("nan"), float("nan")))
            radii.append(float("nan"))
            areas.append(int(len(xx)))
            continue
        mx, my = np.median(xx), np.median(yy)
        distance = np.hypot(xx-mx, yy-my)
        compact = distance <= max(3, 2.25 * float(np.median(distance)))
        xx, yy = xx[compact], yy[compact]
        xlo, xhi = np.percentile(xx, [1, 99])
        ylo, yhi = np.percentile(yy, [1, 99])
        centers.append(((xlo + xhi) / 2, (ylo + yhi) / 2))
        radii.append(((xhi - xlo) + (yhi - ylo)) / 4)
        areas.append(int(len(xx)))
    return {"center": np.asarray(centers), "radius": np.asarray(radii),
            "orange_pixels": np.asarray(areas)}


def ball_motion_summary(track: dict[str, np.ndarray], fps: float,
                        *, crossing_ratio: float = 1.15, window_frames: int = 16) -> dict[str, Any]:
    """Offline scale normalization by late observed ball size, not truth labels."""
    if not math.isfinite(fps) or fps <= 0 or window_frames < 4:
        raise ValueError("Positive finite fps and at least four window frames required")
    r = np.asarray(track["radius"], dtype=float)
    if r.ndim != 1 or len(r) < 5:
        raise ValueError("At least five scalar radius observations required")
    valid = np.isfinite(r) & (r > 0)
    if not valid.all():
        raise ValueError("Missing ball detections require review")
    tail = r[-min(len(r), max(5, round(.5 * fps))):]
    reference = float(np.median(tail))
    ratio = r / reference
    candidates = np.where((ratio[1:] <= crossing_ratio) & (ratio[:-1] > crossing_ratio))[0] + 1
    if not len(candidates):
        raise ValueError("No descending common-radius threshold crossing")
    start = int(candidates[0])
    if start + window_frames > len(r):
        raise ValueError("Insufficient frames after radius crossing")
    left = max(0, start - 4)
    t = np.arange(left, start + 1, dtype=float) / fps
    slope = float(np.polyfit(t, np.log(ratio[left:start + 1]), 1)[0])
    window = ratio[start:start + window_frames]
    visible_t = np.arange(4, dtype=float) / fps
    visible_slope = float(np.polyfit(visible_t, np.log(window[:4]), 1)[0])
    return {"reference_radius_px": reference, "first_radius_px": float(r[0]),
            "crossing_index": start, "crossing_time_s": start / fps,
            "log_contraction_per_s": -slope,
            "window_initial_contraction_per_s": -visible_slope,
            "window_radius_ratio": window.tolist(),
            "window_radius_range": float(np.max(window) - np.min(window)),
            "tail_relative_variation": float(np.std(tail) / reference),
            "valid_detection_fraction": float(valid.mean()),
            "offline_reference_uses_late_frames": True}


def canonical_ball_frames(frames: np.ndarray, track: dict[str, np.ndarray],
                          summary: dict[str, Any], *, side: int = 192,
                          reference_radius: float = 38, n_frames: int = 16,
                          silhouette: bool = True) -> np.ndarray:
    """Derived physical-motion representation; MUST NOT be called raw video.

    Silhouettes contain no clothing, ball texture, camera location, or audio.
    Radius comes from measured video pixels; this is not a physical simulation.
    """
    from PIL import Image
    start = int(summary["crossing_index"])
    # Equal initial radius prevents a threshold-crossing overshoot from making
    # the very first static frame identify a class. Later relative motion stays.
    scale = reference_radius / float(track["radius"][start])
    output = []
    yy, xx = np.mgrid[:side, :side]
    distance = np.hypot(xx - (side - 1) / 2, yy - (side - 1) / 2)
    for i in range(start, start + n_frames):
        radius = float(track["radius"][i]) * scale
        target = np.full((side, side, 3), 24, dtype=np.uint8)
        if silhouette:
            alpha = np.clip(radius + .5 - distance, 0, 1)[..., None]
            target = np.rint(target * (1 - alpha) + np.array([235, 171, 53]) * alpha).astype(np.uint8)
        else:
            cx, cy = track["center"][i]
            half = side / (2 * scale)
            crop = Image.fromarray(frames[i]).crop((cx-half, cy-half, cx+half, cy+half)).resize((side, side))
            raw = np.asarray(crop)
            target[distance <= radius] = raw[distance <= radius]
        output.append(target)
    return np.stack(output)


def frame_difference_features(frames: np.ndarray) -> dict[str, float]:
    gray = frames.astype(np.float32).mean(axis=-1) / 255
    differences = np.abs(np.diff(gray, axis=0))
    return {"mean_abs_frame_difference": float(differences.mean()),
            "p95_abs_frame_difference": float(np.quantile(differences, .95)),
            "static_luminance": float(gray[0].mean())}
