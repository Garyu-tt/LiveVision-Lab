"""Durable, fenced SQLite queue. Only registered local computations are runnable."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


class StaleLease(RuntimeError):
    pass


class Store:
    def __init__(self, path, *, read_only=False):
        self.path = Path(path).resolve()
        if not read_only:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True,
                                  timeout=30, isolation_level=None) if read_only else sqlite3.connect(
                                      self.path, timeout=30, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        if read_only:
            self.db.execute("PRAGMA query_only=ON")
            return
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS jobs (
          id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL,
          state TEXT NOT NULL CHECK(state IN ('queued','running','completed','failed','blocked')),
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
          attempts INTEGER NOT NULL DEFAULT 0, max_attempts INTEGER NOT NULL DEFAULT 3,
          lease_owner TEXT, lease_until REAL, lease_token TEXT,
          dedupe_key TEXT UNIQUE, result TEXT, error TEXT
        );
        CREATE TABLE IF NOT EXISTS checkpoints (
          job_id TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL,
          updated_at TEXT NOT NULL, PRIMARY KEY(job_id,key),
          FOREIGN KEY(job_id) REFERENCES jobs(id)
        );
        CREATE TABLE IF NOT EXISTS events (
          seq INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
          level TEXT NOT NULL, message TEXT NOT NULL, details TEXT NOT NULL,
          previous_hash TEXT NOT NULL, hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS hypotheses (
          id TEXT PRIMARY KEY, title TEXT NOT NULL, status TEXT NOT NULL,
          specification TEXT NOT NULL, specification_hash TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS datasets (
          id TEXT PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL,
          consent_basis TEXT NOT NULL, n_trials INTEGER NOT NULL, sha256 TEXT NOT NULL,
          manifest_path TEXT NOT NULL, registered_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS runtime (
          key TEXT PRIMARY KEY, value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS reports (
          id TEXT PRIMARY KEY, job_id TEXT, name TEXT NOT NULL, kind TEXT NOT NULL,
          n INTEGER NOT NULL, metrics TEXT NOT NULL, notes TEXT NOT NULL,
          created_at TEXT NOT NULL, FOREIGN KEY(job_id) REFERENCES jobs(id)
        );
        CREATE TABLE IF NOT EXISTS ledger (
          id TEXT PRIMARY KEY, amount_usd REAL NOT NULL, reason TEXT NOT NULL,
          authorization TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS jobs_state_created ON jobs(state,created_at);
        ''')

    def close(self):
        self.db.close()

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def _event(self, message, level="info", details=None):
        prior = self.db.execute("SELECT hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        previous = prior[0] if prior else "0" * 64
        stamp = now()
        details_json = canonical(details or {})
        checksum = digest([previous, stamp, level, message, details_json])
        self.db.execute("INSERT INTO events(created_at,level,message,details,previous_hash,hash) VALUES(?,?,?,?,?,?)",
                        (stamp, level, message, details_json, previous, checksum))

    def event(self, message, level="info", details=None):
        with self.transaction():
            self._event(message, level, details)

    def verify_log(self):
        previous = "0" * 64
        n = 0
        for r in self.db.execute("SELECT * FROM events ORDER BY seq"):
            expected = digest([previous, r["created_at"], r["level"], r["message"], r["details"]])
            if r["previous_hash"] != previous or r["hash"] != expected:
                return {"valid": False, "first_invalid_seq": r["seq"], "checked": n}
            previous = r["hash"]
            n += 1
        return {"valid": True, "checked": n, "last_hash": previous,
                "scope": "accidental alteration detection; not independently signed or tamper-proof"}

    def enqueue(self, kind, payload, *, dedupe_key=None, max_attempts=3):
        if not isinstance(kind, str) or not kind:
            raise ValueError("kind required")
        if not 1 <= max_attempts <= 5:
            raise ValueError("max_attempts must be 1..5")
        encoded = canonical(payload)
        with self.transaction():
            if dedupe_key:
                existing = self.db.execute("SELECT id,kind,payload FROM jobs WHERE dedupe_key=?", (dedupe_key,)).fetchone()
                if existing:
                    if existing["kind"] != kind or existing["payload"] != encoded:
                        raise ValueError("dedupe key already belongs to different work")
                    return existing["id"]
            jid, stamp = uuid.uuid4().hex, now()
            self.db.execute("INSERT INTO jobs(id,kind,payload,state,created_at,updated_at,dedupe_key,max_attempts) VALUES(?,?,?,'queued',?,?,?,?)",
                            (jid, kind, encoded, stamp, stamp, dedupe_key, max_attempts))
            self._event("Experiment queued", details={"job_id": jid, "kind": kind})
            return jid

    def claim(self, owner, lease_seconds=120):
        if lease_seconds <= 0:
            raise ValueError("lease must be positive")
        wall = time.time()
        with self.transaction():
            expired = list(self.db.execute("SELECT id,attempts,max_attempts FROM jobs WHERE state='running' AND lease_until<?", (wall,)))
            for r in expired:
                state = "failed" if r["attempts"] >= r["max_attempts"] else "queued"
                self.db.execute("UPDATE jobs SET state=?,lease_owner=NULL,lease_token=NULL,lease_until=NULL,updated_at=?,error=? WHERE id=?",
                                (state, now(), "worker lease expired; computation interrupted", r["id"]))
                self._event("Interrupted computation recovered", "warning", {"job_id": r["id"], "state": state})
            r = self.db.execute("SELECT * FROM jobs WHERE state='queued' ORDER BY created_at,id LIMIT 1").fetchone()
            if r is None:
                return None
            token = uuid.uuid4().hex
            self.db.execute("UPDATE jobs SET state='running',attempts=attempts+1,lease_owner=?,lease_token=?,lease_until=?,updated_at=? WHERE id=?",
                            (owner, token, wall + lease_seconds, now(), r["id"]))
            self._event("Experiment started", details={"job_id": r["id"], "owner": owner, "attempt": r["attempts"] + 1})
            result = dict(self.db.execute("SELECT * FROM jobs WHERE id=?", (r["id"],)).fetchone())
            result["payload"] = json.loads(result["payload"])
            return result

    def _check(self, jid, token):
        row = self.db.execute("SELECT state,lease_token,lease_until FROM jobs WHERE id=?", (jid,)).fetchone()
        if row is None or row["state"] != "running" or row["lease_token"] != token or row["lease_until"] < time.time():
            raise StaleLease("worker no longer owns this experiment")

    def renew(self, jid, token, lease_seconds=120):
        if lease_seconds <= 0:
            raise ValueError("lease must be positive")
        with self.transaction():
            self._check(jid, token)
            self.db.execute("UPDATE jobs SET lease_until=?,updated_at=? WHERE id=?", (time.time() + lease_seconds, now(), jid))

    def checkpoint(self, jid, token, key, value):
        with self.transaction():
            self._check(jid, token)
            stamp = now()
            self.db.execute("INSERT INTO checkpoints VALUES(?,?,?,?) ON CONFLICT(job_id,key) DO UPDATE SET value=excluded.value,updated_at=excluded.updated_at",
                            (jid, key, canonical(value), stamp))
            self.db.execute("INSERT INTO runtime VALUES('last_checkpoint',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (canonical(stamp),))

    def checkpoints(self, jid):
        return {r["key"]: json.loads(r["value"]) for r in self.db.execute("SELECT key,value FROM checkpoints WHERE job_id=?", (jid,))}

    def retry(self, jid, token, error, *, permanent=False):
        """Release owned work without discarding checkpoints; cap retries."""
        with self.transaction():
            self._check(jid, token)
            row = self.db.execute("SELECT attempts,max_attempts FROM jobs WHERE id=?", (jid,)).fetchone()
            state = "failed" if permanent or row["attempts"] >= row["max_attempts"] else "queued"
            self.db.execute("UPDATE jobs SET state=?,error=?,lease_owner=NULL,lease_token=NULL,lease_until=NULL,updated_at=? WHERE id=?",
                            (state, str(error), now(), jid))
            self._event("Experiment " + ("failed" if state == "failed" else "checkpointed for retry"),
                        "error" if state == "failed" else "warning", {"job_id": jid, "error": str(error)})
        return state

    def finish(self, jid, token, result=None, *, state="completed", error=None, report=None):
        if state not in {"completed", "failed", "blocked"}:
            raise ValueError("invalid terminal state")
        with self.transaction():
            self._check(jid, token)
            self.db.execute("UPDATE jobs SET state=?,result=?,error=?,lease_owner=NULL,lease_token=NULL,lease_until=NULL,updated_at=? WHERE id=?",
                            (state, canonical(result) if result is not None else None, error, now(), jid))
            if report:
                self._add_report(report, jid)
            self._event("Experiment " + state, "error" if state == "failed" else "info", {"job_id": jid, "error": error})

    def runtime(self, **values):
        with self.transaction():
            for key, value in values.items():
                self.db.execute("INSERT INTO runtime VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, canonical(value)))

    def hypothesis(self, hid, title, specification, status="preregistered"):
        encoded, sha = canonical(specification), digest(specification)
        with self.transaction():
            old = self.db.execute("SELECT specification_hash FROM hypotheses WHERE id=?", (hid,)).fetchone()
            if old:
                if old[0] != sha:
                    raise ValueError("hypothesis is immutable; register a new version")
                return sha
            self.db.execute("INSERT INTO hypotheses VALUES(?,?,?,?,?,?)", (hid, title, status, encoded, sha, now()))
            self._event("Hypothesis registered", details={"id": hid, "sha256": sha, "status": status})
        return sha

    def dataset(self, *, id, name, kind, consent_basis, n_trials, sha256, manifest_path):
        if kind not in {"synthetic", "physical", "external_physical"}:
            raise ValueError("invalid evidence kind")
        if not consent_basis.strip():
            raise ValueError("authorized provenance required")
        with self.transaction():
            old = self.db.execute("SELECT sha256 FROM datasets WHERE id=?", (id,)).fetchone()
            if old and old[0] != sha256:
                raise ValueError("dataset content changed: use new version id")
            self.db.execute("INSERT OR IGNORE INTO datasets VALUES(?,?,?,?,?,?,?,?)", (id, name, kind, consent_basis, n_trials, sha256, str(manifest_path), now()))

    def _add_report(self, report, jid=None):
        self.db.execute("INSERT INTO reports VALUES(?,?,?,?,?,?,?,?)", (
            report.get("id", uuid.uuid4().hex), jid, report["name"], report["kind"], report["n"],
            canonical(report["metrics"]), canonical(report.get("notes", [])), now()))

    def add_report(self, report):
        with self.transaction():
            self._add_report(report)
            self._event("Research result recorded", details={"name": report["name"], "kind": report["kind"]})

    def snapshot(self):
        self.db.execute("BEGIN")
        try:
            counts = {k: 0 for k in ("queued", "running", "completed", "failed", "blocked")}
            for r in self.db.execute("SELECT state,count(*) n FROM jobs GROUP BY state"):
                counts[r["state"]] = r["n"]
            jobs = []
            for row in self.db.execute("SELECT id,kind,state,created_at,updated_at,error,result,attempts FROM jobs ORDER BY created_at DESC LIMIT 100"):
                r = dict(row)
                r["result"] = json.loads(r["result"]) if r["result"] else None
                jobs.append(r)
            results = []
            for row in self.db.execute("SELECT * FROM reports ORDER BY created_at DESC LIMIT 100"):
                r = dict(row)
                r["metrics"], r["notes"] = json.loads(r["metrics"]), json.loads(r["notes"])
                results.append(r)
            runtime = {r["key"]: json.loads(r["value"]) for r in self.db.execute("SELECT * FROM runtime")}
            runtime["heartbeat_stale"] = time.time() - runtime.get("heartbeat_epoch", 0) > 45
            return {"project": {"name": "LiveVision Lab", "version": "0.1.0", "budget_limit_usd": 300,
                                "spent_usd": self.db.execute("SELECT coalesce(sum(amount_usd),0) FROM ledger").fetchone()[0]},
                    "counts": counts, "jobs": jobs, "runtime": runtime, "results": results,
                    "hypotheses": [dict(r) for r in self.db.execute("SELECT id,title,status,created_at,specification_hash FROM hypotheses ORDER BY created_at DESC")],
                    "datasets": [dict(r) for r in self.db.execute("SELECT id,name,kind,consent_basis,n_trials,sha256 FROM datasets")],
                    "events": [dict(r) for r in self.db.execute("SELECT seq,created_at,level,message FROM events ORDER BY seq DESC LIMIT 100")]}
        finally:
            self.db.execute("COMMIT")

    def backup(self, destination):
        destination = Path(destination).resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination == self.path:
            raise ValueError("backup cannot overwrite live database")
        temp = destination.with_suffix(destination.suffix + ".tmp")
        target = sqlite3.connect(temp)
        try:
            self.db.backup(target)
        finally:
            target.close()
        os.replace(temp, destination)
        return str(destination)
