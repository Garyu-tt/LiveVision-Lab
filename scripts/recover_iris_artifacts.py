"""Resume only an output-directory failure without changing the frozen pilot."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from datetime import datetime, timezone

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prepare_iris import observe, save, sha


def recover(source, out):
    protocol = json.loads((out / "protocol_frozen.json").read_text())
    repo = Path(__file__).resolve().parents[1]
    if sha(repo / "livevision/vision.py") != protocol["vision_source_sha256"]:
        raise ValueError("Frozen vision source changed")
    if sha(repo / "scripts/prepare_iris.py") != protocol["preparation_source_sha256"]:
        raise ValueError("Frozen preparation source changed")
    public = json.loads((out / "blind/manifest.json").read_text())
    measured = json.loads((out / "private/measured_observations.json").read_text())
    mapping = json.loads((out / "private/ground_truth.json").read_text())
    lookup = {x["trial_id"]: x for x in mapping}
    measured_lookup = {x["trial_id"]: x for x in measured}
    (out / "blind_static").mkdir(exist_ok=True)
    log_path = out / "recovery_log.json"
    events = json.loads(log_path.read_text()) if log_path.exists() else []
    for row in public:
        if row["status"] != "failed":
            continue
        if "No such file or directory" not in row.get("error", "") or "blind_static" not in row["error"]:
            continue
        trial = row["trial_id"]
        canonical, observation = observe(source / "media" / lookup[trial]["source"])
        with np.load(out / "blind" / f"{trial}.npz") as prior:
            if not np.array_equal(prior["frames"], canonical):
                raise ValueError("Recovery changed the canonical stimulus")
        Image.fromarray(canonical[0]).save(out / "blind_static" / f"{trial}.png")
        events.append({"trial_id": trial, "failure": row["error"],
                       "resolution": "Created missing output directory and repeated exact frozen preprocessing",
                       "canonical_frames_bit_identical": True,
                       "at_utc": datetime.now(timezone.utc).isoformat()})
        measured_lookup[trial] = {"trial_id": trial,
            "source_sha256": measured_lookup[trial]["source_sha256"], **observation}
        row.clear()
        row.update({"trial_id": trial, "contact_sheet": f"{trial}.png", "status": "ready"})
        save(out / "private/measured_observations.json", [measured_lookup[x["trial_id"]] for x in mapping])
        save(out / "blind/manifest.json", public)
        print("recovered", trial, flush=True)
    hashes = []
    for row in public:
        if row["status"] == "ready":
            with np.load(out / "blind" / (row["trial_id"] + ".npz")) as z:
                hashes.append(hashlib.sha256(z["frames"][0].tobytes()).hexdigest())
    save(out / "blind_static/audit.json", {"first_frame_sha256_unique_count": len(set(hashes)),
         "ready_trials": len(hashes), "interpretation": "Canonical first frames have identical bytes"})
    save(out / "recovery_log.json", events)
    print("ready", sum(x["status"] == "ready" for x in public), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    recover(a.source.resolve(), a.output.resolve())
