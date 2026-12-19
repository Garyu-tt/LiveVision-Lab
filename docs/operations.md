# Local operation and recovery

Run the CLI from the repository root with Python 3.10 or later. Queue/statistics/dashboard are standard-library only. Optional media processing uses local FFmpeg, NumPy and Pillow. Local model installation is separate and is not required by the worker.

```bash
python -m livevision --state state/livevision.sqlite3 init
python -m livevision --state state/livevision.sqlite3 worker --inbox state/inbox --poll 2
python -m livevision --state state/livevision.sqlite3 dashboard --port 8765
```

## Windows login persistence

The operator can run `scripts/install_windows_tasks.ps1` with an explicit `-Python` path. It creates two limited, interactive-user tasks: LiveVisionLab-worker and LiveVisionLab-dashboard, triggered at that user's logon. Neither task uses SYSTEM or highest privileges. The installer refuses an occupied dashboard port or existing task names. Inspect partial results before repeating an interrupted installation. Logs are stored beside the state database. A real reboot test is separate from verifying installed triggers and a running process.

```powershell
Get-ScheduledTask -TaskName 'LiveVisionLab-*'
Stop-ScheduledTask -TaskName 'LiveVisionLab-worker'
Start-ScheduledTask -TaskName 'LiveVisionLab-worker'
```

Stopping the worker retains the queue and completed observations. Abrupt termination leaves a lease that expires before recovery; a stale worker cannot publish its result. Tasks are limited to three automatic restarts with a one-minute interval. No sleep/power policy or firewall rule is changed.

## Authorized queue

The inbox is an operator-controlled local directory, not an Internet submission API. Each `*.job.json` must contain `authorized: true`, a meaningful `authorization_basis`, a whitelisted `kind`, and its `payload`. This field records a trusted operator decision; it does not turn an untrusted file into permission. Ingestion preserves accepted/rejected files and deduplicates content. Registered kinds are evaluate_predictions, feature_extract, integrity_audit and synthetic_smoke.

Dataset manifests bind local assets to hashes, sessions, splits and provenance. Strict isolation is the default. The IRIS pilot explicitly relaxes session overlap only as exploratory research; all related warnings remain visible. Never attach a live website or arbitrary network playlist to this worker.

## Recovery

Read `CONTINUITY.md`, then `status`. Check stale heartbeat, running leases, failed/blocked jobs and changed input hashes before adding new work. Do not rewrite committed predictions. Copy the database with the `backup` CLI, not a naked copy of a live WAL database. Exported snapshots and the hash-linked event log support auditing; this is not cryptographic protection against a privileged administrator.

The worker continues computations without an active chat. It does not call ChatGPT, operate a browser, purchase access or autonomously originate unrestricted jobs. A supported scheduled ChatGPT task may review accumulated results and choose subsequent permitted research work.
