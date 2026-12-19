"""Freeze label-blind algorithm predictions, then score committed runs."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from livevision.statistics import evaluate_trials, compare_paired


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def fixed_probability(value, means):
    if not np.isfinite(value):
        return .5
    return .75 if abs(value-means[1]) < abs(value-means[0]) else .25


def blind_predictions(out):
    # This stage does not open ground_truth.json.
    observations = json.loads((out / "private/measured_observations.json").read_text())
    config = json.loads((out / "model_frozen.json").read_text())
    names = ["cv_motion", "raw_static_late_radius", "raw_background_mean",
             "frozen_motion", "shuffled_motion", "normalized_first_frame", "chance_probability"]
    bundle = {name: [] for name in names}
    for row in observations:
        trial = row["trial_id"]
        if "error" in row:
            for name in names:
                bundle[name].append({"trial_id": trial, "p": .5, "abstain": True, "error": row["error"]})
            continue
        summary = row["summary"]
        begin = time.perf_counter()
        primary_p = fixed_probability(summary[config["feature"]], config["class_means"])
        predict_ms = (time.perf_counter()-begin)*1000
        sequence = np.asarray(summary["window_radius_ratio"])
        rng = np.random.default_rng(int(trial, 16))
        shuffled = rng.permutation(sequence)
        shuffled_feature = -float(np.polyfit(np.arange(4)/60, np.log(shuffled[:4]), 1)[0])
        probabilities = {
            "cv_motion": primary_p,
            "raw_static_late_radius": fixed_probability(summary["reference_radius_px"], config["raw_static_reference_radius_class_means"]),
            "raw_background_mean": fixed_probability(row["background_first_frame_mean"], config["raw_background_class_means"]),
            "frozen_motion": fixed_probability(0, config["class_means"]),
            "shuffled_motion": fixed_probability(shuffled_feature, config["class_means"]),
            "normalized_first_frame": .5,
            "chance_probability": .5}
        for name, p in probabilities.items():
            bundle[name].append({"trial_id": trial, "p": p,
                "latency_ms": row["preprocessing_latency_s"]*1000 if name == "cv_motion" else None,
                "predictor_only_latency_ms": predict_ms if name == "cv_motion" else None})
    path = out / "predictions_cv_frozen.json"
    if path.exists():
        raise FileExistsError("Algorithm predictions already committed")
    save(path, bundle)
    save(out / "predictions_cv_commitment.json", {"sha256": sha(path),
         "model_sha256": sha(out / "model_frozen.json"), "truth_read_by_prediction_stage": False})
    print("predictions_frozen", sha(path), flush=True)


def score(out, external):
    commitment = json.loads((out / "predictions_cv_commitment.json").read_text())
    if sha(out / "predictions_cv_frozen.json") != commitment["sha256"]:
        raise ValueError("Committed algorithm predictions changed")
    if not external:
        raise ValueError("Independent committed predictions required before reveal")
    paths = dict(x.split("=", 1) for x in external)
    external_inputs = {name: {"path": path, "sha256": sha(path)} for name, path in paths.items()}
    save(out / "external_prediction_commitments.json", external_inputs)
    predictions = json.loads((out / "predictions_cv_frozen.json").read_text())
    for name, path in paths.items():
        doc = json.loads(Path(path).read_text())
        predictions[name] = doc if isinstance(doc, list) else doc["predictions"]
    labels = json.loads((out / "private/ground_truth.json").read_text())
    protocol = json.loads((out / "protocol_frozen.json").read_text())
    if sha(out / "private/ground_truth.json") != protocol["truth_commitment_sha256"]:
        raise ValueError("Committed ground truth changed")
    lookup = {x["trial_id"]: x for x in labels}
    metrics, joined = {}, {}
    for name, rows in predictions.items():
        if len(rows) != len(lookup) or {r["trial_id"] for r in rows} != set(lookup):
            raise ValueError(f"{name}: prediction IDs must match all heldout trials")
        joined[name] = [{**r, "y_true": lookup[r["trial_id"]]["y_true"],
                         "session_id": lookup[r["trial_id"]]["session_id"]} for r in rows]
        metrics[name] = evaluate_trials(joined[name], iid=False, bootstrap_samples=2000, seed=1901226)
    comparisons = {name: compare_paired(joined["cv_motion"], joined[name], iid=False, seed=1901226)
                   for name in paths}
    result = {"experiment_id": "IRIS-P01", "kind": "exploratory_real_physical_video_derived_motion",
              "independent_human_observers": 0, "superhuman_claim_supported": False,
              "generalization_to_new_capture_sessions_supported": False,
              "iid_p_values_suppressed": True,
              "reason": "Two capture setups confounded with class; trial independence not asserted",
              "protocol_sha256": sha(out / "protocol_frozen.json"),
              "algorithm_prediction_sha256": commitment["sha256"],
              "external_predictions": external_inputs, "metrics": metrics,
              "paired_comparisons": comparisons, "trials": joined}
    save(out / "results.json", result)
    print(json.dumps({name: {"correct": x["n_correct"], "n": x["n_trials"],
         "accuracy": x["accuracy"], "brier": x["brier_score"]} for name, x in metrics.items()}, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("stage", choices=["predict", "score"])
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--external", action="append", default=[])
    a = p.parse_args()
    if a.stage == "predict":
        blind_predictions(a.output.resolve())
    else:
        score(a.output.resolve(), a.external)
