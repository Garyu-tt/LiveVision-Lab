# LiveVision Lab

Reproducible research into inference from physical observations.

Six components: Local Vision, AI Reasoning, Experiment Engine, Dataset Manager, Statistics and a read-only Dashboard.

## Run

Python 3.10+ runs the queue, statistics and dashboard without third-party packages. Video processing also uses FFmpeg, NumPy and Pillow. Local models are optional.

```bash
python -m livevision --state state/livevision.sqlite3 init
python -m livevision --state state/livevision.sqlite3 worker --inbox state/inbox
python -m livevision --state state/livevision.sqlite3 dashboard --port 8765
python -m unittest discover -s tests -v
```

Open http://127.0.0.1:8765. See `python -m livevision --help`.

The independent local card-observation bench is at http://127.0.0.1:8765/cardlab.
It also runs by opening `livevision/static/cardlab.html` directly. It renders
original scenes and exports observations; it does not operate a game website.

## Evidence

The first exploratory pilot uses twelve licensed IRIS physical recordings: four development clips and eight held-out takes. Camera setup is confounded with class. Measured ball radii are normalized and rendered as silhouette contact sheets. These are visualizations of real measurements, not raw video inputs to the models. All failures and frozen predictions are retained.

There is no independent human comparator and no newly collected physical stand yet. No result in this version establishes superhuman perception. See `docs/dataset_research.md`, `docs/local_vlm_run.md` and the run report for findings and limitations.

Published results and failure analysis: [IRIS pilot](results/iris_pilot/README.md),
[identical-pixel negative control](results/cardlab_null.json),
[Windows restart qualification](results/windows_recovery.json),
[Windows physical-media replay](results/windows_deployment.json),
[live-table technical assessment](docs/Live_Table_Assessment.md),
[complete R01 report in Russian](docs/R01_Report.md).

Acquire the pinned, licensed pilot data and populate a local dashboard:

```bash
python scripts/fetch_iris.py --destination data/iris
python scripts/bootstrap_state.py --enqueue-media
```

The download is bounded to 264 MB. The bootstrap imports the published reports
and enqueues one idempotent local feature replay. A replay is not a new held-out
accuracy experiment. Further model development requires fresh test sessions.

## Persistence

SQLite queue, fenced worker leases, heartbeats, per-trial checkpoints, bounded retries and restart recovery support computation while a chat is inactive. The worker does not contain a continuously running ChatGPT instance. Research judgment resumes in a normal chat or a supported scheduled task. A sleeping or powered-off host cannot process a queue.

Only authorized local materials enter the queue. No external LLM API is required. The budget ceiling is US$300; any paid expense needs separate approval. This version makes no paid API requests.

Read `CONTINUITY.md` before continuing. Preserve frozen predictions and failed experiments; register new versions instead of rewriting evidence after observing outcomes.

## License

Original source is MIT. External data and models retain their licenses. IRIS and its derivatives are CC-BY-NC-4.0, not MIT. No third-party live game footage or account screenshots are included. See `DATA_LICENSES.md`.
