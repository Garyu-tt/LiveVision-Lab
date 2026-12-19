"""Per-user service entry with logs."""
import argparse
import os
import sys
from pathlib import Path

def main():
    p = argparse.ArgumentParser()
    p.add_argument("role", choices=("worker", "dashboard"))
    p.add_argument("--state", required=True)
    p.add_argument("--port", type=int, default=8765)
    a = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    state = Path(a.state).resolve()
    logs = state.parent / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    log = logs / (a.role + ".log")
    if log.exists() and log.stat().st_size > 5000000:
        os.replace(log, log.with_suffix(".previous.log"))
    sys.stdout = sys.stderr = log.open("a", encoding="utf-8", buffering=1)
    sys.path.insert(0, str(root))
    os.chdir(root)
    from livevision.__main__ import main as cli
    argv = ["--state", str(state), a.role]
    if a.role == "worker":
        argv += ["--inbox", str(state.parent / "inbox"), "--poll", "2"]
    else:
        argv += ["--port", str(a.port)]
    print("Starting LiveVision", a.role, flush=True)
    return cli(argv)

if __name__ == "__main__":
    raise SystemExit(main())
