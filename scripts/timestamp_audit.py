"""Audit decoded presentation timestamps from ffprobe JSON; never modifies media."""
from __future__ import annotations
import json
import statistics
from fractions import Fraction


def audit_ffprobe(data: dict, jitter_tolerance: float = 0.01,
                  gap_factor: float = 1.5) -> dict:
    streams = [s for s in data.get("streams", [])
               if s.get("codec_type") == "video"]
    if len(streams) != 1:
        raise ValueError("exactly one video stream is required")
    raw_tb = streams[0].get("time_base")
    if not raw_tb:
        raise ValueError("video stream time_base is required")
    try:
        time_base = Fraction(raw_tb)
    except (ValueError, ZeroDivisionError):
        raise ValueError("invalid time_base")
    frames = data.get("frames")
    if not isinstance(frames, list) or len(frames) < 3:
        raise ValueError("at least three decoded video frames are required")
    pts = []
    for n, frame in enumerate(frames):
        if frame.get("media_type", "video") != "video":
            continue
        raw = frame.get("best_effort_timestamp")
        if raw in (None, "N/A"):
            raise ValueError(f"missing best_effort_timestamp at decoded frame {n}")
        try:
            pts.append(int(raw) * time_base)
        except (ValueError, TypeError):
            raise ValueError(f"invalid presentation timestamp at decoded frame {n}")
    if len(pts) < 3:
        raise ValueError("fewer than three video timestamps")
    intervals = [float(b-a) for a, b in zip(pts, pts[1:])]
    if any(x == 0 for x in intervals):
        raise ValueError("duplicate presentation timestamps")
    if any(x < 0 for x in intervals):
        raise ValueError("non-monotonic presentation timestamps")
    median_interval = statistics.median(intervals)
    if median_interval <= 0:
        raise ValueError("non-positive median frame interval")
    ratios = [abs(x-median_interval)/median_interval for x in intervals]
    mad_ratio = statistics.median(abs(x-median_interval)
                                  for x in intervals) / median_interval
    max_deviation = max(ratios)
    gaps = [i+1 for i, x in enumerate(intervals)
            if x > gap_factor*median_interval]
    nominal_fps = None
    raw_rate = streams[0].get("avg_frame_rate")
    if raw_rate and raw_rate not in ("0/0", "N/A"):
        try:
            rate = float(Fraction(raw_rate))
            if rate > 0:
                nominal_fps = rate
        except (ValueError, ZeroDivisionError):
            pass
    measured_fps = 1.0/median_interval
    warnings = []
    if gaps:
        warnings.append("large presentation-time gaps detected")
    irregular = max_deviation > jitter_tolerance
    if irregular:
        warnings.append("non-uniform presentation-time intervals detected")
    if nominal_fps and abs(nominal_fps-measured_fps)/measured_fps > 0.01:
        warnings.append("nominal average_frame_rate differs from median-PTS rate")
    return {
        "decoded_video_frames": len(pts),
        "time_base": str(time_base),
        "first_pts_seconds": float(pts[0]),
        "last_pts_seconds": float(pts[-1]),
        "median_interval_seconds": median_interval,
        "measured_median_fps": measured_fps,
        "median_absolute_deviation_ratio": mad_ratio,
        "max_interval_deviation_ratio": max_deviation,
        "nominal_avg_frame_rate": nominal_fps,
        "gap_after_decoded_frame_indices": gaps,
        "cadence": "irregular_or_vfr" if irregular else "approximately_cfr",
        "warnings": warnings,
        "limitations": [
            "PTS cadence does not establish exposure time or physical capture cadence",
            "best-effort timestamps may reflect edit lists or decoder timestamp repair",
            "this audit does not inspect dropped sensor frames or camera clock accuracy",
            "a single irregular interval cannot distinguish VFR from timestamp corruption or packet loss"
        ]
    }


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("input", help="ffprobe JSON generated with -show_frames")
    args = parser.parse_args()
    with open(args.input, encoding="utf-8") as handle:
        print(json.dumps(audit_ffprobe(json.load(handle)), indent=2))


if __name__ == "__main__":
    main()
