"""Persistent, local-only experiment runner with leases and trial checkpoints."""
from __future__ import annotations

import hashlib
import math
import os
import random
import signal
import socket
import subprocess
import threading
import time
import uuid
from pathlib import Path

from .dataset import KINDS, load_json, load_manifest, register_dataset, sha256_file
from .statistics import evaluate_trials, validate_trials
from .store import Store, StaleLease, digest, now

JOB_KINDS = frozenset({"evaluate_predictions", "feature_extract", "integrity_audit", "synthetic_smoke"})


class InterruptedJob(RuntimeError):
    pass


class BlockedJob(RuntimeError):
    pass


class Worker:
    def __init__(self, store, *, owner=None, lease_seconds=120, poll_seconds=1, inbox=None):
        if not math.isfinite(lease_seconds) or lease_seconds <= 0:
            raise ValueError("lease_seconds must be finite and positive")
        if not math.isfinite(poll_seconds) or poll_seconds <= 0:
            raise ValueError("poll_seconds must be finite and positive")
        self.store = store
        self.owner = owner or f"{socket.gethostname()}:{os.getpid()}:{uuid.uuid4().hex[:8]}"
        self.lease_seconds = lease_seconds
        self.poll_seconds = poll_seconds
        self.inbox = Path(inbox).resolve() if inbox else None
        self.stop_event = threading.Event()
        self.lease_lost = threading.Event()
        self.current = None

    def stop(self, *_):
        self.stop_event.set()

    def _runtime(self, store, state):
        store.runtime(worker_id=self.owner, worker_state=state, pid=os.getpid(),
                      heartbeat=now(), heartbeat_epoch=time.time(),
                      active_job=self.current["id"] if self.current else None,
                      inbox=str(self.inbox) if self.inbox else None)

    def _heartbeat(self, finished):
        connection = Store(self.store.path)
        try:
            while not finished.wait(min(10.0, self.lease_seconds / 3)):
                try:
                    connection.renew(self.current["id"], self.current["lease_token"], self.lease_seconds)
                    self._runtime(connection, "working")
                except Exception:
                    self.lease_lost.set()
                    return
        finally:
            connection.close()

    def _check(self):
        if self.lease_lost.is_set():
            raise StaleLease("heartbeat failed; this worker cannot commit further results")
        if self.stop_event.is_set():
            raise InterruptedJob("graceful stop requested; resume from durable trial checkpoints")

    def _checkpoint(self, key, value):
        self._check()
        self.store.checkpoint(self.current["id"], self.current["lease_token"], key, value)

    def _input_commitment(self, value, checkpoints):
        commitment = digest(value)
        if "input_commitment" in checkpoints:
            if checkpoints["input_commitment"] != commitment:
                raise ValueError("input changed since checkpoint; create a new experiment")
        else:
            self._checkpoint("input_commitment", commitment)

    def _load_dataset(self, payload):
        exploratory = payload.get("exploratory_session_overlap", False)
        if not isinstance(exploratory, bool):
            raise ValueError("exploratory_session_overlap must be an explicit boolean")
        if "dataset_id" in payload:
            row = self.store.db.execute("SELECT * FROM datasets WHERE id=?", (payload["dataset_id"],)).fetchone()
            if row is None:
                raise ValueError("dataset_id is not registered")
            path = row["manifest_path"]
        elif "manifest_path" in payload:
            path = payload["manifest_path"]
            register_dataset(self.store, path, exploratory_session_overlap=exploratory)
            row = None
        else:
            raise ValueError("registered dataset_id or authorized manifest_path required")
        result = load_manifest(path, exploratory_session_overlap=exploratory)
        if row is not None and result[2]["manifest_sha256"] != row["sha256"]:
            raise ValueError("registered dataset manifest was modified")
        return result

    def _evaluate(self, payload, checkpoints):
        input_path = Path(payload["input_path"]).resolve()
        source = load_json(input_path)
        raw_rows = source if isinstance(source, list) else source.get("trials", source.get("predictions"))
        notes = []
        mapping_commitment = None
        if "dataset_id" in payload or "manifest_path" in payload:
            manifest, dataset_rows, audit = self._load_dataset(payload)
            selected = [r for r in dataset_rows if payload.get("split") is None or r["split"] == payload["split"]]
            truth = {r["trial_id"]: r for r in selected}
            if not isinstance(raw_rows, list) or not all(isinstance(r, dict) for r in raw_rows) or len({r.get("trial_id") for r in raw_rows}) != len(raw_rows):
                raise ValueError("prediction rows must be unique objects")
            opaque_map = None
            if "truth_mapping_path" in payload:
                private = load_json(payload["truth_mapping_path"])
                if not isinstance(source, dict) or not source.get("packet_sha256") or source["packet_sha256"] != private.get("packet_sha256"):
                    raise ValueError("committed predictions and private mapping must identify the same blind packet")
                mapping = private.get("mapping")
                if not isinstance(mapping, list) or not all(isinstance(item, dict) for item in mapping):
                    raise ValueError("invalid private packet mapping")
                opaque_map = {item.get("trial_id"): item for item in mapping}
                if len(opaque_map) != len(mapping) or {r.get("trial_id") for r in raw_rows} != opaque_map.keys():
                    raise ValueError("blind predictions must match every opaque mapping ID exactly")
                source_ids = [item.get("source_trial_id") for item in mapping]
                if len(set(source_ids)) != len(source_ids) or set(source_ids) != truth.keys():
                    raise ValueError("blind mapping must cover the selected source dataset exactly")
                for item in mapping:
                    original = truth[item["source_trial_id"]]
                    if item.get("y_true") != original.get("y_true") or item.get("session_id") != original["session_id"]:
                        raise ValueError("private mapping conflicts with registered ground truth/session")
                mapping_commitment = sha256_file(payload["truth_mapping_path"])
            elif {r.get("trial_id") for r in raw_rows} != truth.keys():
                raise ValueError("prediction IDs must cover the selected dataset exactly")
            rows = []
            for prediction in raw_rows:
                source_id = opaque_map[prediction["trial_id"]]["source_trial_id"] if opaque_map else prediction["trial_id"]
                t = truth[source_id]
                if "y_true" not in t:
                    raise ValueError("dataset truth is unavailable; cannot score")
                if "y_true" in prediction and prediction["y_true"] != t["y_true"]:
                    raise ValueError("prediction-provided truth conflicts with registered truth")
                rows.append({**prediction, "y_true": t["y_true"], "session_id": t["session_id"]})
            kind = manifest["kind"]
            notes.extend(audit["warnings"])
        else:
            if payload.get("evidence_kind", "synthetic") != "synthetic":
                raise ValueError("physical scoring requires a registered dataset and verified provenance")
            if not isinstance(payload.get("consent_basis"), str) or not payload["consent_basis"].strip():
                raise ValueError("authorized consent_basis required for submitted prediction file")
            rows, kind = raw_rows, "synthetic"
        rows = validate_trials(rows)
        self._input_commitment({"file_sha256": sha256_file(input_path), "mapping_sha256": mapping_commitment,
                                "rows": rows, "payload": payload}, checkpoints)
        for row in rows:
            key = "trial:" + row["trial_id"]
            if key not in checkpoints:
                self._checkpoint(key, row)
            elif checkpoints[key] != row:
                raise ValueError("trial content changed after checkpoint")
            self._check()
        report = evaluate_trials(rows, iid=payload.get("iid", False),
                                 bootstrap_samples=payload.get("bootstrap_samples", 2000),
                                 seed=payload.get("seed", 0), bins=payload.get("bins", 10),
                                 threshold=payload.get("threshold", 0.5),
                                 confidence_cutoff=payload.get("confidence_cutoff"))
        notes.append("Scoring alone does not certify blinded collection or independently held-out sessions.")
        return {"input_sha256": sha256_file(input_path), "metrics": report}, {
            "name": payload.get("name", "Prediction evaluation"), "kind": kind,
            "n": len(rows), "metrics": report, "notes": notes}

    def _synthetic(self, payload, checkpoints):
        n = payload.get("n", 200)
        if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= 10000:
            raise ValueError("synthetic n must be an integer in 1..10000")
        seed = payload.get("seed", 0)
        if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
            raise ValueError("seed must be a nonnegative integer")
        strength, delay = payload.get("signal_strength", 1.0), payload.get("trial_delay_ms", 0)
        if not isinstance(strength, (int, float)) or not math.isfinite(strength) or not 0 <= strength <= 5:
            raise ValueError("synthetic signal strength must be in [0,5]")
        if not isinstance(delay, (int, float)) or not math.isfinite(delay) or not 0 <= delay <= 100:
            raise ValueError("synthetic trial delay must be in [0,100] ms")
        self._input_commitment(payload, checkpoints)
        rows = []
        for index in range(n):
            self._check()
            trial_id = f"synthetic-{index:06d}"
            key = "trial:" + trial_id
            if key in checkpoints:
                row = checkpoints[key]
            else:
                start = time.perf_counter()
                random_state = random.Random(int(hashlib.sha256(f"{seed}:{index}".encode()).hexdigest(), 16))
                label = index % 2
                signal_value = (2 * label - 1) * strength + random_state.gauss(0, 1)
                p = 1 / (1 + math.exp(-2 * signal_value)) if strength else 0.5
                if delay:
                    time.sleep(delay / 1000)
                row = {"trial_id": trial_id, "session_id": trial_id, "y_true": label,
                       "p": p, "latency_ms": (time.perf_counter() - start) * 1000}
                self._checkpoint(key, row)
            rows.append(row)
        report = evaluate_trials(rows, iid=True, bootstrap_samples=payload.get("bootstrap_samples", 200), seed=seed)
        return {"n": n, "metrics": report, "physical_evidence": False}, {
            "name": payload.get("name", "Synthetic pipeline smoke test"), "kind": "synthetic",
            "n": n, "metrics": report,
            "notes": ["Generated numeric fixtures, not a physical experiment or a vision-model benchmark.",
                      "Exact session independence here belongs only to the fixture generator."]}

    def _features(self, payload, checkpoints):
        try:
            from .vision import decode_rgb, orange_ball_track, ball_motion_summary, frame_difference_features
        except ImportError as error:
            raise BlockedJob("Optional vision dependencies unavailable: " + str(error)) from error
        manifest, rows, audit = self._load_dataset(payload)
        if payload.get("split") is not None:
            rows = [r for r in rows if r["split"] == payload["split"]]
        if not rows:
            raise ValueError("no trials selected for extraction")
        self._input_commitment({"manifest": audit["manifest_sha256"], "payload": payload}, checkpoints)
        results = []
        mode = payload.get("mode", "frame_difference")
        if mode not in {"frame_difference", "orange_ball"}:
            raise ValueError("unknown local feature extraction mode")
        for row in rows:
            self._check()
            key = "trial:" + row["trial_id"]
            if key in checkpoints:
                result = checkpoints[key]
            else:
                start = time.perf_counter()
                result = {"trial_id": row["trial_id"], "session_id": row["session_id"]}
                try:
                    media = Path(row["resolved_path"])
                    with media.open("rb") as stream:
                        signature = stream.read(16)
                    suffix = media.suffix.lower()
                    if suffix in {".mp4", ".mov"}:
                        valid_container = signature[4:8] == b"ftyp"
                    elif suffix in {".mkv", ".webm"}:
                        valid_container = signature[:4] == b"\x1aE\xdf\xa3"
                    elif suffix == ".avi":
                        valid_container = signature[:4] == b"RIFF" and signature[8:12] == b"AVI "
                    else:
                        valid_container = False
                    if not valid_container:
                        raise ValueError("Only regular local MP4/MOV, Matroska/WebM or AVI containers are admitted; playlists are unsupported")
                    frames, metadata = decode_rgb(row["resolved_path"], fps=payload.get("fps", 60),
                                                   width=payload.get("width", 320),
                                                   max_seconds=payload.get("max_seconds", 8))
                    features = frame_difference_features(frames)
                    if mode == "orange_ball":
                        features.update(ball_motion_summary(orange_ball_track(frames), metadata["sample_fps"]))
                    result.update(features=features, metadata=metadata, error=None)
                except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
                    result.update(features=None, error=f"{type(error).__name__}: {error}")
                result["latency_ms"] = (time.perf_counter() - start) * 1000
                self._checkpoint(key, result)
            results.append(result)
        failed = sum(r.get("error") is not None for r in results)
        metrics = {"n_trials": len(rows), "extracted": len(rows) - failed, "failed": failed}
        return {"trials": results, "audit": audit, **metrics}, {
            "name": payload.get("name", "Local video feature extraction"), "kind": manifest["kind"],
            "n": len(rows), "metrics": metrics,
            "notes": audit["warnings"] + ["Feature extraction does not establish hidden-state accuracy.",
                                            f"Per-trial extraction failures retained: {failed}."]}

    def _audit(self, payload, checkpoints):
        log = self.store.verify_log()
        datasets = []
        for registered in self.store.db.execute("SELECT * FROM datasets").fetchall():
            self._check()
            try:
                manifest, rows, audit = load_manifest(registered["manifest_path"],
                    exploratory_session_overlap=bool(payload.get("exploratory_session_overlap", False)))
                if audit["manifest_sha256"] != registered["sha256"]:
                    raise ValueError("registered dataset manifest changed")
                datasets.append({"id": registered["id"], **audit})
            except (OSError, ValueError) as error:
                datasets.append({"id": registered["id"], "valid": False, "error": str(error)})
            self._checkpoint("dataset:" + registered["id"], datasets[-1])
        result = {"log": log, "datasets": datasets,
                  "valid": log["valid"] and all(item["valid"] for item in datasets)}
        return result, None

    def process(self, job):
        self.current = job
        self.lease_lost.clear()
        finished = threading.Event()
        heartbeat = threading.Thread(target=self._heartbeat, args=(finished,), daemon=True)
        self._runtime(self.store, "working")
        heartbeat.start()
        try:
            if job["kind"] not in JOB_KINDS:
                raise BlockedJob("Unregistered job kind; arbitrary commands and network/API dispatch are unsupported")
            if not isinstance(job["payload"], dict):
                raise ValueError("job payload must be an object")
            checkpoints = self.store.checkpoints(job["id"])
            handlers = {"evaluate_predictions": self._evaluate, "synthetic_smoke": self._synthetic,
                        "feature_extract": self._features, "integrity_audit": self._audit}
            result, report = handlers[job["kind"]](job["payload"], checkpoints)
            self._check()
            self.store.finish(job["id"], job["lease_token"], result, report=report)
        except BlockedJob as error:
            try:
                self.store.finish(job["id"], job["lease_token"], state="blocked", error=str(error))
            except StaleLease:
                pass
        except InterruptedJob as error:
            try:
                self.store.retry(job["id"], job["lease_token"], str(error))
            except StaleLease:
                pass
        except StaleLease:
            # A replacement worker owns the job. No old result or status may win.
            pass
        except Exception as error:
            try:
                self.store.retry(job["id"], job["lease_token"], f"{type(error).__name__}: {error}",
                                 permanent=isinstance(error, (ValueError, TypeError, KeyError)))
            except StaleLease:
                pass
        finally:
            finished.set()
            heartbeat.join(timeout=10)
            self.current = None
            self._runtime(self.store, "waiting")

    def scan_inbox(self):
        """Consume only explicit authorized *.job.json files in the chosen inbox."""
        if self.inbox is None:
            return
        self.inbox.mkdir(parents=True, exist_ok=True)
        for path in sorted(self.inbox.glob("*.job.json"))[:20]:
            if self.stop_event.is_set():
                return
            if path.is_symlink() or not path.is_file():
                continue
            checksum = sha256_file(path)
            outcome = "accepted"
            try:
                envelope = load_json(path, max_bytes=1024 * 1024)
                if not isinstance(envelope, dict) or envelope.get("authorized") is not True:
                    raise ValueError("operator authorized=true marker is required")
                if not isinstance(envelope.get("authorization_basis"), str) or not envelope["authorization_basis"].strip():
                    raise ValueError("authorization_basis is required")
                if envelope.get("kind") not in JOB_KINDS or not isinstance(envelope.get("payload"), dict):
                    raise ValueError("only registered job kinds and object payloads are accepted")
                payload = dict(envelope["payload"])
                for key in ("input_path", "manifest_path", "truth_mapping_path"):
                    if key in payload:
                        material = Path(payload[key])
                        payload[key] = str((path.parent / material).resolve()) if not material.is_absolute() else str(material.resolve())
                self.store.enqueue(envelope["kind"], payload, dedupe_key="inbox:" + checksum,
                                   max_attempts=envelope.get("max_attempts", 3))
            except (OSError, ValueError, TypeError, KeyError) as error:
                outcome = "rejected"
                self.store.event("Inbox job rejected", "warning", {"file": path.name, "error": str(error)})
            archive = self.inbox / outcome
            archive.mkdir(exist_ok=True)
            os.replace(path, archive / (path.name + "." + checksum[:12]))

    def run(self, *, once=False, install_signal_handlers=True):
        previous = {}
        if install_signal_handlers and threading.current_thread() is threading.main_thread():
            for sig in (signal.SIGTERM, signal.SIGINT):
                previous[sig] = signal.signal(sig, self.stop)
        self.store.event("Worker started", details={"owner": self.owner, "pid": os.getpid()})
        self._runtime(self.store, "waiting")
        processed = 0
        try:
            while not self.stop_event.is_set():
                self.scan_inbox()
                job = self.store.claim(self.owner, self.lease_seconds)
                if job:
                    self.process(job)
                    processed += 1
                if once:
                    break
                self._runtime(self.store, "waiting")
                self.stop_event.wait(self.poll_seconds)
        finally:
            self._runtime(self.store, "stopped")
            self.store.event("Worker stopped", details={"owner": self.owner, "processed": processed})
            for sig, old in previous.items():
                signal.signal(sig, old)
        return {"processed": processed, "stopped": self.stop_event.is_set(), "owner": self.owner}
