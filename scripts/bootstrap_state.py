"""Import published evidence and enqueue one authorized local media replay."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from livevision.store import Store, digest
from livevision.dataset import register_dataset, write_exclusive_json


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--state", type=Path, default=ROOT / "state/livevision.sqlite3")
    p.add_argument("--enqueue-media", action="store_true")
    a = p.parse_args()
    s = Store(a.state)
    added = []
    summary = load(ROOT / "results/iris_pilot/summary.json")
    s.hypothesis("IRIS-P01", "Height setting from normalized measured ball motion",
                 {"protocol_sha256": summary["protocol_sha256"],
                  "source": "results/iris_pilot/summary.json", "frozen_before_holdout": True,
                  "independent_session_validation": False}, "completed_exploratory")
    s.hypothesis("PHYSICAL-P02", "Hidden pendulum length across new randomized sessions",
                 {"protocol": "docs/physical_protocol.md", "human_baseline_required": True,
                  "new_session_holdout_required": True}, "awaiting_physical_material")
    s.hypothesis("CARD-NULL-P01", "Different hidden states with identical observation pixels",
                 {"report": "results/cardlab_null.json", "evidence": "synthetic_only"}, "completed_synthetic")
    for method, metrics in summary["metrics"].items():
        rid = "iris-p01-" + method + "-" + digest(metrics)[:12]
        if s.db.execute("SELECT 1 FROM reports WHERE id=?", (rid,)).fetchone():
            continue
        notes = [summary["observation_kind"], summary["inferential_uncertainty"],
                 "No human comparison; public holdout is now exhausted for confirmatory reuse."]
        if "v1" in method:
            notes.append("FAILED ADAPTER: bare-token scoring; excluded from qualified model comparison.")
        s.add_report({"id": rid, "name": "IRIS-P01 derived observations: " + method,
                      "kind": "external_physical", "n": summary["heldout_source_clips"], "metrics": metrics, "notes": notes})
        added.append(rid)
    null_path = ROOT / "results/cardlab_null.json"
    null = load(null_path)
    rid = "card-null-p01-" + digest(null)[:12]
    if not s.db.execute("SELECT 1 FROM reports WHERE id=?", (rid,)).fetchone():
        s.add_report({"id": rid, "name": "Card null: identical-pixel pairs",
                      "kind": "synthetic", "n": null["n_observations"],
                      "metrics": {"n_trials": null["n_observations"], "pairs": null["n_pairs"],
                                  "pixel_equal_pairs": null["pixel_equal_pairs"]},
                      "notes": ["Different hidden colors, identical images; no model accuracy was measured.",
                                "Theoretical balanced-pair ceiling is not a measured LLM score.",
                                "Visible-region detector clean: " + json.dumps(null["clean_face_up_detector"]),
                                "Visible-region detector dark: " + json.dumps(null["low_light_face_up_detector"])]})
        added.append(rid)
    spec = load(ROOT / "experiments/iris_pilot_manifest.json")
    # fetch_iris.py keeps source metadata above the media directory.
    source = ROOT / "data/iris/media"
    media_ready = all((source / f["path"]).is_file() for f in spec["files"])
    job = None
    if media_ready:
        rows = []
        for f in spec["files"]:
            high = "/drop_150/" in f["path"]
            tid = f["lfs"]["oid"][:16]
            rows.append({"trial_id": tid, "session_id": "capture-high" if high else "capture-low",
                         "parent_id": tid, "split": "train" if f["role"] == "development" else "test",
                         "path": f["path"], "sha256": f["lfs"]["oid"], "y_true": int(high)})
        manifest = {"id": "iris-p01-licensed-source-v1", "name": "IRIS 12 licensed physical clips",
                    "kind": "external_physical", "material_root": str(source),
                    "consent_basis": "CC-BY-NC-4.0, attributed noncommercial research",
                    "provenance": {"dataset": spec["dataset"], "revision": spec["revision"],
                                   "license": spec["license"], "attribution": spec["attribution"]},
                    "trials": rows}
        path = a.state.resolve().parent / "iris-source.manifest.json"
        if path.exists():
            if load(path) != manifest:
                raise ValueError("existing manifest differs; do not overwrite research identity")
        else:
            write_exclusive_json(path, manifest)
        register_dataset(s, path, exploratory_session_overlap=True)
        if a.enqueue_media:
            job = s.enqueue("feature_extract", {"manifest_path": str(path),
                "exploratory_session_overlap": True, "mode": "frame_difference", "width": 160,
                "fps": 15, "max_seconds": 3,
                "name": "Owner-local replay: 12 licensed clips, features only"},
                dedupe_key="owner-iris-features-r01")
    s.event("Published evidence imported", details={"reports_added": len(added), "media_ready": media_ready})
    print(json.dumps({"reports_added": len(added), "media_ready": media_ready, "job_id": job}))
    s.close()


if __name__ == "__main__":
    main()
