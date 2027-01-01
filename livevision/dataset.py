"""Authorized local manifests, leakage audits and exclusive blind commitments.

Manifests are trusted operator submissions, not instructions obtained from video
content. File hashing catches exact duplication; it cannot detect every edited
copy. Source/session identities must therefore be retained across derivatives.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import secrets
import shutil
import tempfile
import uuid
from pathlib import Path

from .store import canonical, digest, now

KINDS = {"synthetic", "physical", "external_physical"}
SPLITS = {"train", "development", "validation", "test", "holdout"}


def sha256_file(path):
    hasher = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def load_json(path, max_bytes=32 * 1024 * 1024):
    path = Path(path).resolve()
    if not path.is_file() or path.stat().st_size > max_bytes:
        raise ValueError("JSON input missing, not a regular file, or exceeds size bound")
    def reject_constant(value):
        raise ValueError("nonfinite JSON value: " + value)
    return json.loads(path.read_text(encoding="utf-8"), parse_constant=reject_constant)


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(name + " is required")
    return value


def load_manifest(path, *, exploratory_session_overlap=False, verify_files=True):
    """Validate a manifest and return it, resolved trials and an audit record.

    Only session overlap can be explicitly admitted for exploratory work. Exact
    duplicate media or parent/sibling leakage across splits always fails.
    """
    if not isinstance(exploratory_session_overlap, bool) or not isinstance(verify_files, bool):
        raise ValueError("audit options must be explicit booleans")
    path = Path(path).resolve()
    manifest = load_json(path)
    if not isinstance(manifest, dict):
        raise ValueError("dataset manifest must be an object")
    for field in ("id", "name", "consent_basis"):
        _text(manifest.get(field), field)
    if manifest.get("kind") not in KINDS:
        raise ValueError("dataset kind must be synthetic, physical or external_physical")
    if not isinstance(manifest.get("provenance"), dict) or not manifest["provenance"]:
        raise ValueError("nonempty dataset provenance is required")
    source_rows = manifest.get("trials")
    if not isinstance(source_rows, list) or not source_rows:
        raise ValueError("dataset must contain a nonempty trials list")
    root = Path(manifest.get("material_root", path.parent))
    if not root.is_absolute():
        root = path.parent / root
    root = root.resolve()
    rows, seen, hashes, parents, sessions, warnings = [], set(), {}, {}, {}, []
    for source in source_rows:
        if not isinstance(source, dict):
            raise ValueError("trial must be an object")
        row = dict(source)
        trial_id = _text(row.get("trial_id"), "trial_id")
        if trial_id in seen:
            raise ValueError("duplicate trial_id: " + trial_id)
        seen.add(trial_id)
        session = _text(row.get("session_id"), "session_id")
        split = row.get("split")
        if split not in SPLITS:
            raise ValueError("invalid or missing dataset split")
        parent = _text(row.get("parent_id"), "parent_id")
        file_path = Path(_text(row.get("path"), "path"))
        file_path = (root / file_path).resolve() if not file_path.is_absolute() else file_path.resolve()
        if not file_path.is_relative_to(root):
            raise ValueError("material path escapes declared material_root")
        expected = row.get("sha256")
        if not isinstance(expected, str) or len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
            raise ValueError("every trial requires a lowercase SHA-256 commitment")
        if verify_files and sha256_file(file_path) != expected:
            raise ValueError("material SHA-256 mismatch for " + trial_id)
        if expected in hashes:
            raise ValueError("duplicate media hash: " + trial_id + " and " + hashes[expected])
        hashes[expected] = trial_id
        if parent in parents and parents[parent] != split:
            raise ValueError("parent/sibling leakage across splits: " + parent)
        parents[parent] = split
        if session in sessions and sessions[session] != split:
            message = "session overlap across splits: " + session
            if not exploratory_session_overlap:
                raise ValueError(message)
            if message not in warnings:
                warnings.append(message)
        sessions[session] = split
        if "y_true" in row and (not isinstance(row["y_true"], (int, bool)) or row["y_true"] not in (0, 1)):
            raise ValueError("y_true must be binary when provided")
        row["resolved_path"] = str(file_path)
        rows.append(row)
    audit = {"valid": True, "n_trials": len(rows), "n_sessions": len(sessions),
             "manifest_sha256": digest(manifest), "files_verified": verify_files,
             "exploratory_session_overlap": bool(exploratory_session_overlap),
             "warnings": warnings,
             "limitations": ["Exact hash and declared lineage audit; altered or unrecorded duplicates may evade detection.",
                             "Source/session identity and usage authorization are supplied by the dataset operator."]}
    if exploratory_session_overlap:
        audit["warnings"].append("Exploratory override enabled: this is not an independent session-held-out evaluation.")
    return manifest, rows, audit


def register_dataset(store, path, *, exploratory_session_overlap=False):
    manifest, rows, audit = load_manifest(path, exploratory_session_overlap=exploratory_session_overlap)
    # Check separate registered manifests as well, so splitting a leaky dataset
    # into two files does not evade the ordinary within-manifest audit.
    for registered in store.db.execute("SELECT id,manifest_path FROM datasets"):
        if registered["id"] == manifest["id"]:
            continue
        prior_manifest, prior_rows, _ = load_manifest(registered["manifest_path"],
                                                     exploratory_session_overlap=True,
                                                     verify_files=False)
        prior_provenance = canonical(prior_manifest["provenance"])
        shared_source = prior_provenance == canonical(manifest["provenance"])
        for old in prior_rows:
            for new in rows:
                if old["sha256"] == new["sha256"] and old["split"] != new["split"]:
                    raise ValueError("cross-dataset exact media leakage")
                if shared_source and old["parent_id"] == new["parent_id"] and old["split"] != new["split"]:
                    raise ValueError("cross-dataset parent/sibling leakage")
                if shared_source and old["session_id"] == new["session_id"] and old["split"] != new["split"]:
                    if not exploratory_session_overlap:
                        raise ValueError("cross-dataset session leakage")
                    audit["warnings"].append("Cross-dataset session overlap admitted for exploratory analysis.")
    store.dataset(id=manifest["id"], name=manifest["name"], kind=manifest["kind"],
                  consent_basis=manifest["consent_basis"], n_trials=len(rows),
                  sha256=audit["manifest_sha256"], manifest_path=str(Path(path).resolve()))
    store.event("Dataset integrity audited", details={"id": manifest["id"], **audit})
    return audit


def write_exclusive_json(path, value):
    """Publish a complete fsynced file atomically; an existing commit never changes."""
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".livevision-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(canonical(value) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        # Hard linking exposes complete bytes and atomically refuses overwrite.
        os.link(temporary, path)
        # Windows does not permit opening a directory through os.open. The
        # file is fsynced and the NTFS hard link is still exclusive/atomic.
        if os.name != "nt":
            directory = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return sha256_file(path)


def commit_predictions(path, predictions, *, packet_sha256=None):
    """Freeze blind predictions before opening truth; labels are forbidden."""
    if not isinstance(predictions, list) or not predictions:
        raise ValueError("predictions must be a nonempty list")
    clean, ids = [], set()
    allowed = {"trial_id", "p", "latency_ms", "abstain", "reason", "model_id", "run_id"}
    for source in predictions:
        if not isinstance(source, dict) or set(source) - allowed:
            raise ValueError("prediction contains unknown fields or truth/source metadata")
        row = dict(source)
        tid = _text(row.get("trial_id"), "trial_id")
        if tid in ids:
            raise ValueError("duplicate prediction trial_id")
        ids.add(tid)
        p = row.get("p")
        if isinstance(p, bool) or not isinstance(p, (int, float)) or not math.isfinite(p) or not 0 <= p <= 1:
            raise ValueError("prediction p must be finite and in [0,1]")
        if row.get("latency_ms") is not None:
            latency = row["latency_ms"]
            if isinstance(latency, bool) or not isinstance(latency, (int, float)) or not math.isfinite(latency) or latency < 0:
                raise ValueError("invalid prediction latency")
        if "abstain" in row and not isinstance(row["abstain"], bool):
            raise ValueError("abstain must be boolean")
        clean.append(row)
    if packet_sha256 is not None and (len(packet_sha256) != 64 or any(c not in "0123456789abcdef" for c in packet_sha256)):
        raise ValueError("invalid packet SHA-256")
    value = {"schema_version": 1, "committed_at": now(), "packet_sha256": packet_sha256,
             "predictions": clean}
    return {"path": str(Path(path).resolve()), "sha256": write_exclusive_json(path, value), "n": len(clean)}


def blind_packet(manifest_path, destination, *, split="test", exploratory_session_overlap=False):
    """Copy media under opaque names; return private mapping separately.

    Filenames, source paths, session labels and ground truth are excluded from
    the public manifest. Container metadata/visual clues still require review;
    copying bytes does not automatically remove an embedded answer.
    """
    manifest, rows, audit = load_manifest(manifest_path,
                                         exploratory_session_overlap=exploratory_session_overlap)
    selected = [row for row in rows if row["split"] == split]
    if not selected:
        raise ValueError("no trials for selected split")
    # Opaque filenames do not hide a class-sorted or session-sorted input order.
    # Shuffle before copying so both manifest order and file creation order change.
    secrets.SystemRandom().shuffle(selected)
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    assets = destination / "assets"
    assets.mkdir()
    public, private = [], []
    for row in selected:
        opaque = uuid.uuid4().hex
        suffix = Path(row["resolved_path"]).suffix.lower()
        if suffix not in {".mp4", ".mov", ".avi", ".mkv", ".png", ".jpg", ".jpeg", ".webm", ".npz"}:
            suffix = ".media"
        relative = "assets/" + opaque + suffix
        shutil.copyfile(row["resolved_path"], destination / relative)
        public.append({"trial_id": opaque, "media_ref": relative})
        private.append({"trial_id": opaque, "source_trial_id": row["trial_id"],
                        "session_id": row["session_id"], "y_true": row.get("y_true"),
                        "sha256": row["sha256"]})
    packet = {"schema_version": 1, "trials": public,
              "metadata_review_required": True,
              "notice": "Source names and truth removed from manifest; media bytes still require clue/metadata review."}
    sha = write_exclusive_json(destination / "manifest.json", packet)
    return {"packet_path": str(destination / "manifest.json"), "packet_sha256": sha,
            "private_mapping": private, "dataset_sha256": audit["manifest_sha256"]}
