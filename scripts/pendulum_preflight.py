"""LV-P01 trajectory-only engineering preflight (NOT physical evidence).

Run from repo: python scripts/pendulum_preflight.py --output state/pendulum-preflight-r02.json
No video, labels, network, GPU or model API needed by estimate().
"""
import argparse
import hashlib
import json
import math
import platform
from pathlib import Path
import numpy as np

CONFIG = {
    "version": "R02-v1",
    "frequency_min_hz": 0.6,
    "frequency_max_hz": 1.6,
    "frequency_steps": 201,
    "length_boundary_m": 0.30,
    "gravity_m_s2": 9.81,
    "min_duration_s": 3.0,
    "min_points": 20,
    "max_gap_s": 0.8,
    "min_fit": 0.65,
    "min_cross_class_gap": 0.15,
    "seed": 2026121902,
    "trials_per_condition": 40,
}
CONDITIONS = ["30fps", "15fps", "5fps", "jitter_dropout", "high_noise",
              "short_2s", "static", "noise_only", "shuffled"]
def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()

def estimate(t, x):
    """Fit sinusoid + offset + linear drift on actual sample times, not frame indices.

    Output is an uncalibrated class decision or explicit abstention, NOT a probability.
    Inputs are already tracked positions. No claim about pixel extraction.
    """
    t, x = np.asarray(t, dtype=float), np.asarray(x, dtype=float)
    def reject(reason):
        return {"decision": None, "reason": reason}
    if t.ndim != 1 or x.ndim != 1 or t.shape != x.shape or not np.isfinite(t).all() or not np.isfinite(x).all():
        return reject("invalid_input")
    if len(t) < CONFIG["min_points"]:
        return reject("too_few_points")
    t = t - t[0]
    dt = np.diff(t)
    if np.any(dt <= 0):
        return reject("nonmonotonic_time")
    if t[-1] < CONFIG["min_duration_s"]:
        return reject("short_duration")
    if dt.max() > CONFIG["max_gap_s"]:
        return reject("large_gap")
    drift = np.column_stack((np.ones(len(t)), t - t.mean()))
    base = x - drift @ np.linalg.lstsq(drift, x, rcond=None)[0]
    sse0 = float(base @ base)
    if sse0 <= np.finfo(float).eps * max(1.0, float(x @ x)):
        return reject("no_motion")
    freqs = np.linspace(CONFIG["frequency_min_hz"], CONFIG["frequency_max_hz"], CONFIG["frequency_steps"])
    threshold = math.sqrt(CONFIG["gravity_m_s2"] / CONFIG["length_boundary_m"]) / (2 * math.pi)
    scores = []
    for f in freqs:
        z = np.column_stack((drift, np.cos(2 * np.pi * f * t), np.sin(2 * np.pi * f * t)))
        residual = x - z @ np.linalg.lstsq(z, x, rcond=None)[0]
        scores.append(1 - float(residual @ residual) / sse0)
    scores = np.asarray(scores)
    i = int(np.argmax(scores))
    f, fit = float(freqs[i]), float(scores[i])
    is_long = f < threshold
    gap = fit - float(np.max(scores[(freqs < threshold) != is_long]))
    out = {"decision": None, "frequency_hz": f, "length_estimate_m": CONFIG["gravity_m_s2"] / (2 * math.pi * f)**2,
           "fit": fit, "cross_class_gap": gap}
    if fit < CONFIG["min_fit"]:
        return {**out, "reason": "weak_periodicity"}
    if gap < CONFIG["min_cross_class_gap"]:
        return {**out, "reason": "ambiguous_class"}
    return {**out, "decision": int(is_long), "reason": "accepted"}

def make_fixture(rng, condition, label):
    fps = {"15fps": 15, "5fps": 5}.get(condition, 30)
    duration = 2 if condition == "short_2s" else 6
    t = np.arange(0, duration, 1/fps)
    if condition == "jitter_dropout":
        t += rng.uniform(-0.2/fps, 0.2/fps, len(t))
        t = t[rng.random(len(t)) >= 0.3]
    length = (0.4 if label else 0.2) + rng.uniform(-0.005, 0.005)
    f = math.sqrt(9.81 / length) / (2 * math.pi)
    amp = rng.uniform(8, 24)
    phase = rng.uniform(0, 2 * math.pi)
    x = rng.uniform(80, 160) + rng.uniform(-1, 1)*t + amp*np.exp(-0.05*t)*np.cos(2*np.pi*f*t + phase)
    noise = amp * (0.8 if condition == "high_noise" else 0.05)
    x += rng.normal(0, noise, len(t))
    if condition == "static":
        x[:] = 100
    elif condition == "noise_only":
        x = rng.normal(100, 8, len(t))
    elif condition == "shuffled":
        x = rng.permutation(x)
    return t, x

def run():
    rng = np.random.default_rng(CONFIG["seed"])
    # Fail closed on bad timestamps and missing observations.
    t = np.arange(180)/30
    assert estimate(t, np.ones(len(t)))["decision"] is None
    assert estimate(t[::-1], np.cos(t))["reason"] == "nonmonotonic_time"
    assert estimate(t, np.full(len(t), np.nan))["reason"] == "invalid_input"
    assert estimate(t[:2], np.ones(2))["reason"] == "too_few_points"
    assert estimate(t + (t > 2)*2, np.cos(t))["reason"] == "large_gap"
    predictions, truth = [], {}
    for condition in CONDITIONS:
        labels = rng.permutation([0, 1] * (CONFIG["trials_per_condition"]//2))
        for label in labels:
            trial_id = f"{rng.bytes(16).hex()}"
            t, x = make_fixture(rng, condition, int(label))
            prediction = estimate(t, x)
            predictions.append({"trial_id": trial_id, "condition": condition, **prediction})
            truth[trial_id] = int(label)
    frozen_hash = digest(predictions)
    summaries = {}
    for condition in CONDITIONS:
        rows = [r for r in predictions if r["condition"] == condition]
        accepted = [r for r in rows if r["decision"] is not None]
        correct = sum(r["decision"] == truth[r["trial_id"]] for r in accepted)
        summaries[condition] = {"n": len(rows), "accepted": len(accepted), "correct": correct,
            "wrong": len(accepted)-correct, "abstained": len(rows)-len(accepted),
            "coverage": len(accepted)/len(rows),
            "accepted_accuracy": correct/len(accepted) if accepted else None,
            "all_trial_half_credit": (correct + 0.5*(len(rows)-len(accepted)))/len(rows)}
    return {"evidence_kind":"synthetic_trajectory_engineering_only", "physical_evidence":False,
            "source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "config":CONFIG, "config_sha256":digest(CONFIG), "predictions_sha256":frozen_hash,
            "environment":{"python":platform.python_version(),"numpy":np.__version__},
            "input_guard_assertions":5, "summary":summaries, "predictions":predictions,
            "synthetic_truth":truth,
            "limitations":["Same process generates synthetic truth and predictions; not independent blinding.",
                "No raw video, human data, model inference, calibration, or physical capture.",
                "Sinusoidal generator is matched to the estimator; success does not establish real-world transfer.",
                "Half-credit abstentions are descriptive chance-equivalent scoring, not calibrated probabilities."]}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    result = run()
    # Exclusive create preserves previous run. A new experiment needs a new path.
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("predictions","synthetic_truth")}, indent=2))
