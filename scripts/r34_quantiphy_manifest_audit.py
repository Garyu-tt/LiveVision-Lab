#!/usr/bin/env python3
"""Audit QuantiPhy validation CSV structure without emitting ground-truth values.

Usage: python r34_quantiphy_manifest_audit.py validation_dataset.csv
The report intentionally contains counts and structural diagnostics only.
"""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REQUIRED = {"video_id", "video_source", "video_type", "fps", "inference_type", "question", "ground_truth_prior", "ground_truth_posterior"}

def audit(path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = set(reader.fieldnames or [])
        missing = sorted(REQUIRED - fields)
        rows = list(reader)
    by_video = defaultdict(list)
    source_counts = Counter()
    type_counts = Counter()
    duplicate_keys = Counter()
    malformed = 0
    for row in rows:
        video = (row.get("video_id") or "").strip()
        source = (row.get("video_source") or "").strip()
        question = (row.get("question") or "").strip()
        if not video or not source or not question:
            malformed += 1
        by_video[video].append(row)
        source_counts[source] += 1
        type_counts[(row.get("video_type") or "").strip()] += 1
        duplicate_keys[(video, question)] += 1
    return {
        "rows": len(rows),
        "unique_video_ids": len([k for k in by_video if k]),
        "source_row_counts": dict(sorted(source_counts.items())),
        "video_type_row_counts": dict(sorted(type_counts.items())),
        "max_questions_per_video": max((len(v) for k, v in by_video.items() if k), default=0),
        "duplicate_video_question_keys": sum(n - 1 for n in duplicate_keys.values() if n > 1),
        "malformed_rows": malformed,
        "missing_required_columns": missing,
        "ground_truth_values_emitted": False,
        "unit_of_independence": "source_video_or_physical_session_not_QA_row",
    }

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: r34_quantiphy_manifest_audit.py validation_dataset.csv")
    print(json.dumps(audit(sys.argv[1]), indent=2, sort_keys=True))
