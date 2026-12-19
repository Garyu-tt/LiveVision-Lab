"""Local research CLI. No external API or arbitrary command execution."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .dataset import (blind_packet, commit_predictions, load_json,
                      register_dataset, write_exclusive_json)
from .store import Store


def parser():
    result = argparse.ArgumentParser(prog="livevision", description="LiveVision Lab local research process")
    result.add_argument("--state", default=os.environ.get("LIVEVISION_STATE", "state/livevision.sqlite3"),
                        help="Persistent SQLite state path")
    sub = result.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="Initialize state without overwriting existing experiments")
    sub.add_parser("status", help="Print current research snapshot")
    enqueue = sub.add_parser("enqueue", help="Submit one registered local computation")
    enqueue.add_argument("kind")
    enqueue.add_argument("payload", help="JSON file containing the job payload")
    enqueue.add_argument("--dedupe-key")
    enqueue.add_argument("--max-attempts", type=int, default=3)
    worker = sub.add_parser("worker", help="Process authorized local jobs independently of the chat")
    worker.add_argument("--once", action="store_true")
    worker.add_argument("--poll", type=float, default=1)
    worker.add_argument("--lease", type=float, default=120)
    worker.add_argument("--inbox", help="Read only operator-authored *.job.json submissions here")
    dashboard = sub.add_parser("dashboard", help="Read-only local dashboard")
    dashboard.add_argument("--port", type=int, default=8765)
    hypothesis = sub.add_parser("register-hypothesis", help="Freeze a new hypothesis version")
    hypothesis.add_argument("specification", help="JSON with id, title and specification")
    dataset = sub.add_parser("register-dataset", help="Verify provenance, hashes and split isolation")
    dataset.add_argument("manifest")
    dataset.add_argument("--exploratory-session-overlap", action="store_true")
    backup = sub.add_parser("backup", help="Create a consistent SQLite backup")
    backup.add_argument("destination")
    export = sub.add_parser("export", help="Export an immutable JSON state snapshot")
    export.add_argument("destination")
    packet = sub.add_parser("blind-packet", help="Create opaque media packet and separate private mapping")
    packet.add_argument("manifest")
    packet.add_argument("destination")
    packet.add_argument("--truth-file", required=True)
    packet.add_argument("--split", default="test")
    packet.add_argument("--exploratory-session-overlap", action="store_true")
    commit = sub.add_parser("commit-predictions", help="Exclusively freeze predictions before scoring")
    commit.add_argument("input")
    commit.add_argument("destination")
    commit.add_argument("--packet-sha256")
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    connection = None
    try:
        if args.command == "blind-packet":
            destination = Path(args.destination).resolve()
            truth = Path(args.truth_file).resolve()
            if truth.is_relative_to(destination):
                raise ValueError("private truth mapping must be outside the blind packet")
            if truth.exists():
                raise FileExistsError("truth file already exists")
            result = blind_packet(args.manifest, destination, split=args.split,
                                  exploratory_session_overlap=args.exploratory_session_overlap)
            private = result.pop("private_mapping")
            write_exclusive_json(truth, {"packet_sha256": result["packet_sha256"], "mapping": private})
            result["truth_file"] = str(truth)
        elif args.command == "commit-predictions":
            source = load_json(args.input)
            predictions = source if isinstance(source, list) else source["predictions"]
            result = commit_predictions(args.destination, predictions, packet_sha256=args.packet_sha256)
        else:
            connection = Store(args.state)
            if args.command == "init":
                result = {"state": str(connection.path), "initialized": True}
            elif args.command == "status":
                result = connection.snapshot()
            elif args.command == "enqueue":
                from .worker import JOB_KINDS
                if args.kind not in JOB_KINDS:
                    raise ValueError("unsupported job kind: " + args.kind)
                payload = load_json(args.payload)
                if not isinstance(payload, dict):
                    raise ValueError("payload must be a JSON object")
                for key in ("input_path", "manifest_path", "truth_mapping_path"):
                    if key in payload:
                        local = Path(payload[key])
                        payload[key] = str((Path(args.payload).resolve().parent / local).resolve()) if not local.is_absolute() else str(local.resolve())
                result = {"job_id": connection.enqueue(args.kind, payload,
                          dedupe_key=args.dedupe_key, max_attempts=args.max_attempts)}
            elif args.command == "worker":
                from .worker import Worker
                result = Worker(connection, lease_seconds=args.lease, poll_seconds=args.poll,
                                inbox=args.inbox).run(once=args.once)
            elif args.command == "dashboard":
                from .server import serve
                connection.close()
                connection = None
                serve(args.state, port=args.port)
                result = {"dashboard": "stopped"}
            elif args.command == "register-hypothesis":
                value = load_json(args.specification)
                result = {"id": value["id"], "sha256": connection.hypothesis(
                    value["id"], value["title"], value["specification"], value.get("status", "preregistered"))}
            elif args.command == "register-dataset":
                result = register_dataset(connection, args.manifest,
                                          exploratory_session_overlap=args.exploratory_session_overlap)
            elif args.command == "backup":
                result = {"backup": connection.backup(args.destination)}
            elif args.command == "export":
                result = {"path": str(Path(args.destination).resolve()),
                          "sha256": write_exclusive_json(args.destination, connection.snapshot())}
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"error": f"{type(error).__name__}: {error}"}), file=sys.stderr)
        return 2
    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
