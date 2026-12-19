#!/usr/bin/env python3
"""Audit and optionally package the public R01 source/evidence release.

Default: audit only, no archive or export files are written.
Build only after the release owner declares inputs ready:
    python scripts/package_release.py --build

Original research files and commitments are never edited or redacted. Ordinary
workspace paths in historical metadata are retained to preserve their hashes.
Actual credential/private-host findings stop the build without printing values.
"""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import os
import re
import sys
import tempfile
import zipfile
import zlib
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any

RELEASE = "LiveVision-Lab-R01"
ARCHIVE_NAME = "LiveVision-Lab-R01-Source-and-Evidence.zip"
ROOT_FILES = {
    "README.md", "LICENSE", "DATA_LICENSES.md", "CONTINUITY.md", "pyproject.toml",
    ".gitignore", "requirements.txt", "requirements-vlm.lock",
}
PUBLIC_TREES = {"livevision", "docs", "tests", "scripts", "results", "experiments"}
TEXT_SUFFIXES = {".py", ".ps1", ".sh", ".md", ".txt", ".json", ".jsonl",
                 ".toml", ".yaml", ".yml", ".html", ".css", ".js", ".svg", ".lock", ".csv", ".tsv"}
EXCLUDED_PARTS = {".git", ".venv", "venv", "env", "__pycache__", ".pytest_cache",
                  ".cache", "cache", "caches", "private", "state", "secrets",
                  "credentials", "weights", "models", "node_modules", "raw",
                  "videos", "downloads", "screenshots", "research_candidates",
                  ".ssh", ".aws", ".azure", ".kube", ".config"}
EXCLUDED_SUFFIXES = {".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".hevc",
                     ".h264", ".npz", ".npy", ".sqlite", ".sqlite3", ".db",
                     ".wal", ".shm", ".safetensors", ".pt", ".pth", ".bin",
                     ".onnx", ".gguf", ".pkl", ".pickle", ".pyc", ".pyo",
                     ".pem", ".key", ".p12", ".pfx", ".log", ".zip"}
IRIS_ROOT_FILES = {
    "protocol_frozen.json", "model_frozen.json", "results.json",
    "predictions_cv_frozen.json", "predictions_cv_commitment.json",
    "external_prediction_commitments.json", "native_chatgpt_predictions.json",
    "recovery_log.json", "post_experiment_hardening.json",
}
IRIS_RUNS = {"local_vlm_run01", "local_vlm_repeat_first", "local_vlm_run02_whitespace"}
OPAQUE_PNG = re.compile(r"[0-9a-f]{12}\.png\Z")
DEVELOPMENT_PNG = re.compile(r"development_(?:50|150)_0[12]\.png\Z")
CARD_OBSERVATION_PNG = re.compile(r"[0-9a-f]{32}\.png\Z")
CARD_EVIDENCE_MAX_BYTES = 30_000_000
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True,
                       allow_nan=False) + "\n").encode("utf-8")


def exclusion_reason(relative: PurePosixPath) -> str | None:
    parts = [part.casefold() for part in relative.parts]
    if any(part in EXCLUDED_PARTS or part.startswith((".venv", ".cache")) for part in parts):
        return "private_state_cache_or_raw_directory"
    if relative.suffix.casefold() in EXCLUDED_SUFFIXES:
        return "raw_media_model_state_or_binary_extension"
    name = relative.name.casefold()
    if name == "private_truth.json":
        return "private_truth_file"
    if name.startswith(".env") or name.endswith(("-wal", "-shm")):
        return "environment_or_database_sidecar"
    if re.search(r"(?:inventory|credential|secret|cookie|session_token|host_status)", name):
        return "inventory_or_sensitive_filename"
    if relative.suffix.casefold() in {".png", ".jpg", ".jpeg", ".webp"} and re.search(
        r"(?:casino|account|screen|capture|desktop|vbet|baccarat)", name
    ):
        return "third_party_or_account_capture"
    return None


def selected(relative: PurePosixPath) -> bool:
    """Use a positive selection; unexpected artifact directories stay out."""
    if exclusion_reason(relative):
        return False
    parts = relative.parts
    suffix = relative.suffix.casefold()
    if len(parts) == 1:
        return relative.name in ROOT_FILES or bool(re.fullmatch(r"requirements[-\w]*\.(?:txt|lock)", relative.name))
    if parts[:2] == ("data", "cardlab-null"):
        if parts == ("data", "cardlab-null", "frozen_cardlab.py"):
            return True
        return len(parts) == 4 and parts[2] == "observations" and (
            parts[3] == "manifest.json" or bool(CARD_OBSERVATION_PNG.fullmatch(parts[3]))
        )
    if parts[0] in PUBLIC_TREES:
        if relative.as_posix() == "results/cardlab_preview.png":
            return True
        return suffix in TEXT_SUFFIXES
    if len(parts) < 3 or parts[:2] != ("artifacts", "iris_pilot"):
        return False
    tail = parts[2:]
    if len(tail) == 1:
        return tail[0] in IRIS_ROOT_FILES
    folder = tail[0]
    if folder in IRIS_RUNS or folder == "frozen_sources":
        return suffix in TEXT_SUFFIXES
    if folder == "ablation":
        return len(tail) == 2 and tail[1] in {
            "protocol.json", "prediction_commitment.json", "predictions.json", "results.json"
        }
    if folder in {"blind", "blind_static", "local_vlm_repro_input"}:
        return len(tail) == 2 and (
            bool(OPAQUE_PNG.fullmatch(tail[1])) or tail[1] in {"manifest.json", "prompt.json", "audit.json"}
        )
    if folder == "development":
        return len(tail) == 2 and (
            bool(DEVELOPMENT_PNG.fullmatch(tail[1])) or tail[1] == "observations.json"
        )
    return False


SECRET_PATTERNS = {
    "private_key_material": re.compile(r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----"),
    "github_token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    "slack_token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{15,}\b"),
    "openai_style_key": re.compile(r"\bsk-(?:(?:proj|svcacct)-)?[A-Za-z0-9_-]{20,}\b"),
    "aws_access_key": re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "google_api_key": re.compile(r"\bAIza[A-Za-z0-9_-]{30,}\b"),
    "credential_in_url": re.compile(r"https?://[^\s/@:]+:[^\s/@]+@", re.I),
    "bearer_credential": re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]{20,}"),
    "url_query_credential": re.compile(r"(?i)[?&](?:access_token|api_key|refresh_token|password)=[^\s&\"<>]{8,}"),
}
IPV4 = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])")
PRIVATE_DNS = re.compile(r"\b(?:[A-Za-z0-9-]+\.)+(?:local|internal|lan)\b", re.I)
WORKSPACE_PATH = re.compile(r"/(?:workspace|tmp|home/agent|opt/codex)/[^\s\"'<>]*")
HOST_FIELD = re.compile(
    r'''(?i)["'](?:hostname|host_name|computer_name|machine_name|node_key|target_host|ssh_host|private_ip)["']\s*:\s*["']([^"']+)["']'''
)
SENSITIVE_ASSIGNMENT = re.compile(
    r'''(?i)["'](?:api_key|access_token|refresh_token|client_secret|password|passwd)["']\s*[:=]\s*["']([^"']{12,})["']'''
)


def audit_text(relative: str, text: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    findings: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    def add(rule: str, match: re.Match[str]) -> None:
        findings.append({"path": relative, "line": text.count("\n", 0, match.start()) + 1,
                         "rule": rule, "matched_value_sha256": sha256(match.group().encode())})
    for rule, pattern in SECRET_PATTERNS.items():
        for match in pattern.finditer(text):
            add(rule, match)
    for match in IPV4.finditer(text):
        try:
            address = ipaddress.ip_address(match.group())
        except ValueError:
            continue
        if address.is_private and not (address.is_loopback or address.is_unspecified):
            # Documentation-only RFC 5737 ranges are not owner infrastructure.
            if any(address in ipaddress.ip_network(net) for net in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")):
                continue
            add("private_ipv4_address", match)
    for match in PRIVATE_DNS.finditer(text):
        add("private_dns_name", match)
    for match in HOST_FIELD.finditer(text):
        value = match.group(1).casefold()
        if value not in {"localhost", "127.0.0.1", "::1", "example", "example.com", "unknown"} and not value.startswith(("<", "${")):
            add("host_inventory_field", match)
    for match in SENSITIVE_ASSIGNMENT.finditer(text):
        value = match.group(1).casefold()
        if not any(marker in value for marker in ("example", "placeholder", "redacted", "your_", "your-", "dummy", "test_", "<")):
            add("sensitive_literal_assignment", match)
    path_matches = list(WORKSPACE_PATH.finditer(text))
    if path_matches:
        warnings.append({"path": relative, "rule": "ordinary_workspace_paths_retained",
                         "count": len(path_matches), "content_modified": False})
    return findings, warnings


def png_metadata(data: bytes) -> list[str]:
    """Inspect ancillary text without modifying the original PNG bytes."""
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Invalid PNG signature")
    position, texts, ended = 8, [], False
    while position + 12 <= len(data):
        length = int.from_bytes(data[position:position + 4], "big")
        kind = data[position + 4:position + 8]
        chunk = data[position + 8:position + 8 + length]
        if position + 12 + length > len(data):
            raise ValueError("Truncated PNG chunk")
        expected_crc = int.from_bytes(data[position + 8 + length:position + 12 + length], "big")
        if zlib.crc32(kind + chunk) & 0xFFFFFFFF != expected_crc:
            raise ValueError("PNG CRC mismatch")
        if kind == b"eXIf":
            raise ValueError("EXIF metadata is not allowed in generated release previews")
        if kind == b"tEXt":
            texts.append(chunk.decode("latin-1"))
        elif kind == b"zTXt":
            keyword, rest = chunk.split(b"\0", 1)
            if not rest or rest[0] != 0:
                raise ValueError("Invalid PNG text compression")
            decompressor = zlib.decompressobj()
            plain = decompressor.decompress(rest[1:], 1024 * 1024)
            if decompressor.unconsumed_tail:
                raise ValueError("PNG text metadata exceeds limit")
            texts.append(keyword.decode("latin-1") + " " + plain.decode("latin-1"))
        elif kind == b"iTXt":
            keyword, rest = chunk.split(b"\0", 1)
            if len(rest) < 2:
                raise ValueError("Invalid PNG international text")
            compressed, method = rest[0], rest[1]
            language, translated, payload = rest[2:].split(b"\0", 2)
            if compressed:
                if method != 0:
                    raise ValueError("Unknown PNG text compression")
                decompressor = zlib.decompressobj()
                payload = decompressor.decompress(payload, 1024 * 1024)
                if decompressor.unconsumed_tail:
                    raise ValueError("PNG text metadata exceeds limit")
            texts.append(b" ".join((keyword, language, translated, payload)).decode("utf-8"))
        position += 12 + length
        if kind == b"IEND":
            ended = True
            break
    if not ended or position != len(data):
        raise ValueError("Missing IEND or unrecognized trailing PNG content")
    return texts


def reject_nonfinite(value: str) -> None:
    raise ValueError("Nonfinite JSON number: " + value)


def audit_file(relative: str, data: bytes) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    path = PurePosixPath(relative)
    if path.suffix.casefold() == ".png":
        texts = png_metadata(data)
    else:
        text = data.decode("utf-8-sig")
        texts = [text]
        if path.suffix == ".json":
            json.loads(text, parse_constant=reject_nonfinite)
        elif path.suffix == ".jsonl":
            for line in text.splitlines():
                if line.strip():
                    json.loads(line, parse_constant=reject_nonfinite)
    findings, warnings = [], []
    for text in texts:
        found, warned = audit_text(relative, text)
        findings.extend(found)
        warnings.extend(warned)
    return findings, warnings


def verify_commitments(payload: dict[str, bytes]) -> list[dict[str, str]]:
    checks: list[dict[str, str]] = []
    def check(relative: str, expected: str) -> None:
        if relative not in payload:
            raise ValueError("Required committed file is missing from selection: " + relative)
        actual = sha256(payload[relative])
        if actual != expected:
            raise ValueError("Original commitment mismatch: " + relative)
        checks.append({"path": relative, "sha256": actual})
    prefix = "artifacts/iris_pilot/"
    for run in sorted(IRIS_RUNS):
        base = prefix + run + "/"
        receipt = json.loads(payload[base + "COMMITTED.json"])
        for field, name in (("predictions_json_sha256", "predictions.json"),
                            ("predictions_jsonl_sha256", "predictions.jsonl"),
                            ("protocol_sha256", "protocol.json"),
                            ("model_metadata_sha256", "model_metadata.json")):
            check(base + name, receipt[field])
        protocol = json.loads(payload[base + "protocol.json"])
        source_base = base + "source/"
        if source_base + "reasoning.py" not in payload and run == "local_vlm_repeat_first":
            source_base = prefix + "local_vlm_run01/source/"
        check(source_base + "reasoning.py", protocol["predictor_code_sha256"])
        check(source_base + "run_local_vlm.py", protocol["runner_code_sha256"])
    frozen_base = prefix + "frozen_sources/"
    for relative, expected in json.loads(payload[frozen_base + "SHA256.json"]).items():
        safe = PurePosixPath(relative)
        if safe.is_absolute() or ".." in safe.parts:
            raise ValueError("Unsafe path in frozen source manifest")
        check(frozen_base + safe.as_posix(), expected)
    for receipt in json.loads(payload[prefix + "external_prediction_commitments.json"]).values():
        check(receipt["path"], receipt["sha256"])
    receipt = json.loads(payload[prefix + "predictions_cv_commitment.json"])
    check(prefix + "predictions_cv_frozen.json", receipt["sha256"])
    check(prefix + "model_frozen.json", receipt["model_sha256"])
    null_report = json.loads(payload["results/cardlab_null.json"])
    check("livevision/cardlab.py", null_report["renderer_source_sha256"])
    check("data/cardlab-null/frozen_cardlab.py", null_report["renderer_source_sha256"])
    card_base = "data/cardlab-null/observations/"
    check(card_base + "manifest.json", null_report["public_manifest_sha256"])
    public_manifest = json.loads(payload[card_base + "manifest.json"])
    expected_images = set()
    for observation in public_manifest["observations"]:
        name = observation["file"]
        if not CARD_OBSERVATION_PNG.fullmatch(name):
            raise ValueError("Invalid file name in synthetic public manifest")
        relative = card_base + name
        if relative not in payload:
            raise ValueError("Missing synthetic null-control observation: " + relative)
        expected_images.add(relative)
    selected_images = {name for name in payload if name.startswith(card_base) and name.endswith(".png")}
    if expected_images != selected_images or len(expected_images) != len(public_manifest["observations"]):
        raise ValueError("Synthetic PNG selection differs from the original public manifest")
    return checks


def collect(project_root: Path) -> tuple[dict[str, bytes], dict[str, Any]]:
    payload: dict[str, bytes] = {}
    excluded = Counter()
    findings, warnings = [], []
    # os.walk does not traverse symlinked directories. Prune private trees
    # before enumeration; the release audit does not need to read them.
    for directory, dirs, files in os.walk(project_root, followlinks=False):
        dirs.sort()
        files.sort()
        keep = []
        for name in dirs:
            path = Path(directory) / name
            relative = PurePosixPath(path.relative_to(project_root).as_posix())
            reason = exclusion_reason(relative)
            if path.is_symlink():
                excluded["symlink_directory"] += 1
            elif reason:
                excluded[reason] += 1
            else:
                keep.append(name)
        dirs[:] = keep
        for name in files:
            path = Path(directory) / name
            relative = PurePosixPath(path.relative_to(project_root).as_posix())
            if not selected(relative):
                excluded[exclusion_reason(relative) or "outside_positive_selection"] += 1
                continue
            if path.is_symlink():
                raise ValueError("Selected file is a symlink: " + relative.as_posix())
            if path.stat().st_size > MAX_FILE_BYTES:
                raise ValueError("Selected file exceeds size limit: " + relative.as_posix())
            data = path.read_bytes()
            found, warned = audit_file(relative.as_posix(), data)
            findings.extend(found)
            warnings.extend(warned)
            payload[relative.as_posix()] = data
    if sum(map(len, payload.values())) > MAX_TOTAL_BYTES:
        raise ValueError("Release selection exceeds the 64 MiB total limit")
    if sum(len(data) for name, data in payload.items() if name.startswith("data/cardlab-null/")) >= CARD_EVIDENCE_MAX_BYTES:
        raise ValueError("Synthetic card evidence must remain below 30 MB")
    if findings:
        return payload, {"status": "blocked", "findings": findings,
                         "warnings": warnings, "excluded_counts": dict(excluded)}
    checks = verify_commitments(payload)
    return payload, {
        "status": "passed", "findings": [], "warnings": warnings,
        "excluded_counts": dict(excluded), "verified_commitments": checks,
        "content_redactions": [], "original_research_files_modified": False,
        "audit_scope": "Positive file selection; credential/private-host patterns; JSON validity; PNG ancillary metadata and CRC; frozen commitment hashes. Pattern scanning is not a proof of absence of all sensitive information.",
    }


def release_readme() -> bytes:
    return """# LiveVision Lab R01 — source and research evidence

This bundle contains the public implementation, tests, research protocols,
descriptive results, measured-radius contact sheets, frozen prediction files,
raw local-model answers, model settings and historical source snapshots.
It also includes the original synthetic card-laboratory preview, null report,
256 original generated PNG observations, their public manifest and the frozen
Python renderer. The synthetic observation addition is limited to under 30 MB.

## Evidence limits

The physical-video pilot uses derived observations from licensed IRIS videos:
circles rendered from measured apparent ball radii, with equal first-frame size.
They are not raw-video VLM inputs or simulated physical trajectories. There are
eight held-out source recordings and two class-confounded capture setups, with
no independent human-observer baseline. No superhuman conclusion is supported.

Native ChatGPT recorded 8/8 on this small pilot. Corrected local SmolVLM recorded
4/8. The initial local model adapter's 6/8 is retained as a failed scoring
adapter experiment: it omitted valid whitespace-prefixed answer tokens. It must
not replace the corrected result. Read results/iris_pilot/README.md and
docs/local_vlm_run.md for all failures, caveats, timing boundaries and controls.

## Intentionally omitted

- Downloaded source videos and model weights/checkpoints.
- NPZ/NumPy intermediate arrays, temporary runs, caches and Python environments.
- Live state databases and their journals, private directories and host inventory.
- Credentials, account/desktop/casino screenshots and third-party live streams.

No casino/account image is part of the selected PNG files. Included PNGs are the
measured blind/development silhouette sheets, their controls/replay input,
results/cardlab_preview.png and the original synthetic null-control observations
under data/cardlab-null/observations/. The latter enable direct pixel/byte
comparisons without regenerating the images. Their original public manifest and
data/cardlab-null/frozen_cardlab.py are included; private_truth.json is excluded.

## Reproduce with licensed public data

See DATA_LICENSES.md and experiments/iris_pilot_manifest.json. IRIS is the work
of Rasul Khanbayov, Mohamed Rayan Barhdadi, Erchin Serpedin and Hasan Kurban:
https://huggingface.co/datasets/rasulkhanbayov/IRIS
The pinned dataset revision is d880e23bdd462f9f64e09fada43d250ac309cfa2.
The source and attributed measurement derivatives retain CC-BY-NC-4.0 terms;
the software license does not replace the data license or grant commercial use.

The pinned downloader validates the selected public files and enforces a size
cap. Run on an authorized computation host, not as a heavy laptop installation:

```bash
python scripts/fetch_iris.py --destination data/iris
```

Follow results/iris_pilot/README.md for preparation, inference, controls and
scoring. Fresh preparation creates new opaque IDs. Historical source snapshots
and hashes are retained for audit, while private working mappings are omitted.
The published scored trial labels are already revealed; this spent pilot must
not be treated as a fresh confirmatory set after further model or prompt tuning.

Model weights are optional and omitted. docs/local_vlm_run.md documents the
official pinned SmolVLM download, local CPU runner and requirements-vlm.lock.
No hosted LLM API key or paid inference service is required. Core queue,
statistics and dashboard operation are documented in README.md and
docs/operations.md. Existing operational state is deliberately not restored
from this public archive; initialize a fresh local state directory.

## Integrity and export policy

All included original files retain their exact bytes. Original commitments
were checked against their prediction/protocol/metadata files and historical
sources before packaging. Ordinary temporary /workspace paths in some historical
metadata are retained for byte integrity; they are not usable host credentials.
No silent redaction, path replacement, result rewriting or re-signing occurred.

SHA256SUMS.json records explicit relative paths, sizes and SHA-256 values for
every payload file, including this README and EXPORT_AUDIT.json. The two checksum
manifest files exclude themselves to avoid circular hashes. From the extracted
LiveVision-Lab-R01 directory, standard tools can verify the text manifest:

```bash
sha256sum -c SHA256SUMS.txt
```

EXPORT_AUDIT.json records the selection policy, exclusion counts, nonsecret
warnings and verified historical commitments. ZIP entries contain no original
filesystem ownership, extended attributes or absolute archive paths. Checksums
establish file integrity, not the truth of a scientific claim.
""".encode("utf-8")


def add_export_metadata(payload: dict[str, bytes], audit: dict[str, Any]) -> dict[str, bytes]:
    result = dict(payload)
    result["RELEASE_README.md"] = release_readme()
    result["EXPORT_AUDIT.json"] = json_bytes(audit)
    entries = [{"path": relative, "bytes": len(data), "sha256": sha256(data),
                "origin": "original_unmodified" if relative in payload else "generated_release_document",
                "content_modified": False}
               for relative, data in sorted(result.items())]
    result["SHA256SUMS.json"] = json_bytes({
        "release": RELEASE, "path_base": "extracted release directory",
        "hash": "SHA-256", "manifest_exclusions": ["SHA256SUMS.json", "SHA256SUMS.txt"],
        "files": entries,
    })
    result["SHA256SUMS.txt"] = "".join(
        f"{item['sha256']}  {item['path']}\n" for item in entries
    ).encode("utf-8")
    return result


def build_archive(project_root: Path, output: Path, payload: dict[str, bytes],
                  audit: dict[str, Any], *, overwrite: bool = False) -> dict[str, Any]:
    required_release_files = {"docs/R01_Report.md", "CONTINUITY.md", "results/windows_deployment.json"}
    missing = sorted(required_release_files - payload.keys())
    if missing:
        raise ValueError("Release evidence is not ready: " + ", ".join(missing))
    if output.exists() and not overwrite:
        raise FileExistsError("Archive already exists; use --overwrite only for an intentional replacement")
    # Refuse a mixed snapshot if an included original changed during auditing.
    for relative, original in payload.items():
        path = project_root / relative
        if not path.is_file() or path.is_symlink() or path.read_bytes() != original:
            raise ValueError("An input changed during audit: " + relative)
    export = add_export_metadata(payload, audit)
    output.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary_name = tempfile.mkstemp(prefix=".livevision-release-", suffix=".zip", dir=output.parent)
    os.close(handle)
    temporary = Path(temporary_name)
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED,
                             compresslevel=9, strict_timestamps=True) as archive:
            for relative, data in sorted(export.items()):
                info = zipfile.ZipInfo(RELEASE + "/" + relative, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = (0o100644 << 16)
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        with zipfile.ZipFile(temporary, "r") as archive:
            expected_names = {RELEASE + "/" + name for name in export}
            if set(archive.namelist()) != expected_names:
                raise ValueError("Archive member set differs from audited selection")
            for relative, data in export.items():
                if sha256(archive.read(RELEASE + "/" + relative)) != sha256(data):
                    raise ValueError("Archive verification failed: " + relative)
        with temporary.open("rb") as handle:
            os.fsync(handle.fileno())
        if overwrite:
            os.replace(temporary, output)
        else:
            os.link(temporary, output)  # Atomic, fails if another build created output.
            temporary.unlink()
        os.chmod(output, 0o644)
        return {"status": "created", "archive": str(output), "files": len(export),
                "bytes": output.stat().st_size, "sha256": sha256(output.read_bytes()),
                "manifest_sha256": sha256(export["SHA256SUMS.json"]),
                "original_research_files_modified": False}
    finally:
        temporary.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path)
    parser.add_argument("--build", action="store_true", help="Create the archive after a clean audit; default only audits")
    parser.add_argument("--overwrite", action="store_true", help="Intentionally replace an existing release archive")
    args = parser.parse_args()
    project_root = args.project_root.resolve(strict=True)
    output = (args.output or project_root.parent / "deliverables" / ARCHIVE_NAME).resolve()
    try:
        payload, audit = collect(project_root)
        summary = {"mode": "build" if args.build else "audit_only", "status": audit["status"],
                   "selected_files": len(payload), "selected_bytes": sum(map(len, payload.values())),
                   "findings": audit.get("findings", []), "warnings": audit.get("warnings", []),
                   "excluded_counts": audit["excluded_counts"],
                   "verified_commitments": len(audit.get("verified_commitments", [])),
                   "archive_written": False}
        if audit["status"] != "passed":
            print(json.dumps(summary, ensure_ascii=False, indent=2))
            return 2
        if args.build:
            summary.update(build_archive(project_root, output, payload, audit, overwrite=args.overwrite))
            summary["archive_written"] = True
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError) as error:
        print(json.dumps({"status": "blocked", "error": str(error), "archive_written": False}, ensure_ascii=False, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
