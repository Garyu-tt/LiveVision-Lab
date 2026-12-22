"""R12: frozen R02 sinusoid estimator on external optical angle traces.
Exploratory engineering transfer, no raw pixels, not independently blinded.
No model/API calls. Only local text inputs and NumPy.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from scripts.pendulum_preflight import estimate, CONFIG, digest
from livevision.dataset import write_exclusive_json, sha256_file

def predict(root):
    root = Path(root)
    manifest = json.loads((root / "observations.json").read_text(encoding="utf-8"))
    rows = []
    for item in manifest:
        f = root / (item["trial_id"] + ".txt")
        row = dict(trial_id=item["trial_id"], source_sha256=item["sha256"])
        try:
            if sha256_file(f) != item["sha256"]:
                raise ValueError("input_hash_mismatch")
            lines = f.read_text(encoding="utf-8-sig").splitlines()
            if lines[0].split()[:3] != ["Tempo", "Angle", "omega"] or lines[1].split()[:3] != ["s", "degrees", "degrees/s"]:
                raise ValueError("unexpected_header")
            data = np.array([[float(s) for s in line.split()[:2]] for line in lines[2:] if line.strip()])
            if data.ndim != 2 or data.shape[1] != 2 or not len(data):
                raise ValueError("invalid_shape")
            t, x = data.T
            if not np.isfinite(data).all() or np.any(np.diff(t) <= 0):
                raise ValueError("invalid_time_or_data")
            keep = t - t[0] <= 6.0
            t, x = t[keep], x[keep]
            row.update(n_samples=len(t), duration_s=float(t[-1]-t[0]), **estimate(t,x))
        except (OSError, ValueError, IndexError) as e:
            row.update(decision=None, reason="parse_or_integrity_failure", detail=str(e))
        rows.append(row)
    result = dict(scope="exploratory external physical optical-angle trace transfer, not raw-video or blinded confirmation",
                  estimator_config=CONFIG, estimator_sha256=sha256_file(Path(__file__).with_name("pendulum_preflight.py")),
                  adapter_sha256=sha256_file(__file__), input_manifest_sha256=sha256_file(root / "observations.json"),
                  predictions_sha256=digest(rows), predictions=rows)
    return result

def score(pred, truth):
    rows = pred["predictions"]
    if pred["predictions_sha256"] != digest(rows):
        raise ValueError("predictions changed")
    by_id = {r["trial_id"]:r for r in truth}
    if len(by_id) != len(truth) or len({r["trial_id"] for r in rows}) != len(rows) or set(by_id) != {r["trial_id"] for r in rows}:
        raise ValueError("truth/prediction mismatch")
    scored = []
    for r in rows:
        t = by_id[r["trial_id"]]
        if t["sha256"] != r["source_sha256"]:
            raise ValueError("hash mismatch")
        length = t["length_m"]
        label = int(length > CONFIG["length_boundary_m"])
        decision = r["decision"]
        scored.append({**r,"source_name":t["source_name"],"nominal_length_m":length,"label":label,
            "outcome":"abstain" if decision is None else "correct" if label == decision else "wrong",
            "absolute_length_error_m":abs(r["length_estimate_m"]-length) if "length_estimate_m" in r else None})
    def summarize(rs):
        c = sum(r["outcome"]=="correct" for r in rs)
        w = sum(r["outcome"]=="wrong" for r in rs)
        a = len(rs)-c-w
        return dict(n=len(rs),correct=c,wrong=w,abstained=a,coverage=(c+w)/len(rs),
            all_trial_accuracy=c/len(rs),half_credit=(c+0.5*a)/len(rs),accepted_accuracy=c/(c+w) if c+w else None)
    short,long = ([r for r in scored if r["label"]==y] for y in [0,1])
    summary = summarize(scored)
    summary.update(short=summarize(short),long=summarize(long),majority_accuracy=max(len(short),len(long))/len(scored),
        uniform_expected_accuracy=0.5,balanced_all_trial_accuracy=(summarize(short)["all_trial_accuracy"]+summarize(long)["all_trial_accuracy"])/2)
    accepted_errors = [r["absolute_length_error_m"] for r in scored if r["outcome"]!="abstain" and r["absolute_length_error_m"] is not None]
    summary["median_accepted_length_error_m"]=float(np.median(accepted_errors)) if accepted_errors else None
    return dict(scope=pred["scope"],prediction_digest=pred["predictions_sha256"],summary=summary,records=scored)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["predict","score"])
    p.add_argument("root",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--predictions",type=Path)
    a=p.parse_args()
    if a.mode=="predict":
        out=predict(a.root)
    else:
        if not a.predictions: p.error("--predictions required")
        out=score(json.loads(a.predictions.read_text(encoding="utf-8")),json.loads((a.root/"truth.json").read_text(encoding="utf-8")))
    print("sha256",write_exclusive_json(a.output,out))
    print(json.dumps(out.get("summary",out.get("predictions")),indent=2))
