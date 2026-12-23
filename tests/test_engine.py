"""Durability, independence boundaries and actual subprocess restart tests."""
from __future__ import annotations

import concurrent.futures
import http.client
import json
import signal
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from livevision.dataset import (blind_packet, commit_predictions, load_manifest,
                                register_dataset, sha256_file)
from livevision.server import make_server
from livevision.store import Store, StaleLease
from livevision.worker import Worker


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.path = self.root / "state.sqlite3"
        self.store = Store(self.path)

    def tearDown(self):
        self.store.close()
        self.temporary.cleanup()

    def manifest(self, **overrides):
        rows = []
        for i in range(2):
            path = self.root / f"secret-outcome-{i}.mp4"
            path.write_bytes(f"fixture-media-{i}".encode())
            rows.append({"trial_id": f"source-trial-{i}", "session_id": f"session-{i}",
                         "parent_id": f"original-{i}", "path": path.name,
                         "sha256": sha256_file(path), "split": "train" if i == 0 else "test",
                         "y_true": i})
        value = {"id": "fixture-v1", "name": "Authorized fixture", "kind": "physical",
                 "consent_basis": "self-created test bytes", "provenance": {"source": "unit-test"},
                 "trials": rows, **overrides}
        path = self.root / "manifest.json"
        path.write_text(json.dumps(value))
        return path, value

    def test_two_simultaneous_connections_cannot_claim_same_job(self):
        jid = self.store.enqueue("synthetic_smoke", {"n": 2})
        barrier = threading.Barrier(2)
        def claim(owner):
            connection = Store(self.path)
            try:
                barrier.wait(timeout=5)
                return connection.claim(owner)
            finally:
                connection.close()
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(claim, f"worker-{i}") for i in range(2)]
            jobs = [future.result(timeout=10) for future in futures]
        winners = [job for job in jobs if job is not None]
        self.assertEqual(len(winners), 1)
        self.assertEqual(winners[0]["id"], jid)
        self.assertEqual(winners[0]["attempts"], 1)

    def test_expired_worker_is_fenced_before_and_after_reassignment(self):
        jid = self.store.enqueue("synthetic_smoke", {"n": 2})
        old = self.store.claim("old", lease_seconds=0.03)
        self.store.checkpoint(jid, old["lease_token"], "saved", {"n": 1})
        time.sleep(0.05)
        with self.assertRaises(StaleLease):
            self.store.checkpoint(jid, old["lease_token"], "late", {"n": 2})
        new = self.store.claim("new")
        self.assertNotEqual(new["lease_token"], old["lease_token"])
        with self.assertRaises(StaleLease):
            self.store.finish(jid, old["lease_token"], {"winner": "stale"})
        self.assertEqual(self.store.checkpoints(jid), {"saved": {"n": 1}})
        self.store.finish(jid, new["lease_token"], {"winner": "new"})
        result = json.loads(self.store.db.execute("SELECT result FROM jobs WHERE id=?", (jid,)).fetchone()[0])
        self.assertEqual(result["winner"], "new")

    def test_retry_limit_and_unknown_job_dispatch(self):
        jid = self.store.enqueue("synthetic_smoke", {"n": 2}, max_attempts=2)
        job = self.store.claim("one")
        self.assertEqual(self.store.retry(jid, job["lease_token"], "temporary error"), "queued")
        job = self.store.claim("two")
        self.assertEqual(self.store.retry(jid, job["lease_token"], "temporary error"), "failed")
        self.assertIsNone(self.store.claim("three"))
        jid = self.store.enqueue("shell", {"command": "never executed"})
        Worker(self.store).run(once=True, install_signal_handlers=False)
        self.assertEqual(self.store.db.execute("SELECT state FROM jobs WHERE id=?", (jid,)).fetchone()[0], "blocked")

    def test_hypothesis_commitment_cannot_be_rewritten(self):
        checksum = self.store.hypothesis("h1", "Frozen endpoint", {"n": 100, "accuracy": 0.6})
        self.assertEqual(checksum, self.store.hypothesis("h1", "Frozen endpoint", {"n": 100, "accuracy": 0.6}))
        with self.assertRaises(ValueError):
            self.store.hypothesis("h1", "After seeing results", {"n": 20, "accuracy": 0.9})
        self.assertTrue(self.store.verify_log()["valid"])

    def test_session_hash_and_parent_leakage_are_rejected(self):
        path, value = self.manifest()
        self.assertTrue(load_manifest(path)[2]["valid"])
        value["trials"][1]["session_id"] = value["trials"][0]["session_id"]
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, "session"):
            load_manifest(path)
        self.assertTrue(load_manifest(path, exploratory_session_overlap=True)[2]["warnings"])
        value["trials"][1]["parent_id"] = value["trials"][0]["parent_id"]
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, "parent"):
            load_manifest(path, exploratory_session_overlap=True)
        value["trials"][1]["parent_id"] = "different-parent"
        value["trials"][1]["path"] = value["trials"][0]["path"]
        value["trials"][1]["sha256"] = value["trials"][0]["sha256"]
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, "duplicate media"):
            load_manifest(path, exploratory_session_overlap=True)

    def test_tampered_material_and_cross_dataset_leakage_rejected(self):
        path, value = self.manifest()
        register_dataset(self.store, path)
        other = dict(value, id="fixture-v2", trials=[dict(value["trials"][0], split="test")])
        other_path = self.root / "other.json"
        other_path.write_text(json.dumps(other))
        with self.assertRaisesRegex(ValueError, "cross-dataset"):
            register_dataset(self.store, other_path)
        (self.root / value["trials"][0]["path"]).write_bytes(b"edited material")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            load_manifest(path)

    def test_blind_packet_removes_truth_and_source_names(self):
        path, value = self.manifest()
        packet = blind_packet(path, self.root / "blind")
        public = json.loads(Path(packet["packet_path"]).read_text())
        encoded = json.dumps(public)
        for private in ("y_true", "secret-outcome", "source-trial", "session-", str(self.root)):
            self.assertNotIn(private, encoded)
        self.assertEqual(len(public["trials"]), 1)
        self.assertEqual(packet["private_mapping"][0]["y_true"], 1)
        self.assertTrue(public["metadata_review_required"])

    def test_prediction_commit_is_exclusive_and_rejects_answer_fields(self):
        destination = self.root / "committed.json"
        first = commit_predictions(destination, [{"trial_id": "opaque", "p": 0.3}])
        with self.assertRaises(FileExistsError):
            commit_predictions(destination, [{"trial_id": "opaque", "p": 0.9}])
        self.assertEqual(sha256_file(destination), first["sha256"])
        with self.assertRaises(ValueError):
            commit_predictions(self.root / "bad.json", [{"trial_id": "opaque", "p": 0.9, "y_true": 1}])

    def test_inbox_requires_explicit_authorized_envelopes(self):
        inbox = self.root / "inbox"
        inbox.mkdir()
        bad = inbox / "unapproved.job.json"
        bad.write_text(json.dumps({"kind": "synthetic_smoke", "payload": {"n": 2}}))
        worker = Worker(self.store, inbox=inbox)
        worker.scan_inbox()
        self.assertEqual(self.store.snapshot()["counts"]["queued"], 0)
        self.assertEqual(len(list((inbox / "rejected").iterdir())), 1)
        good = inbox / "approved.job.json"
        good.write_text(json.dumps({"authorized": True, "authorization_basis": "operator supplied numeric fixture",
                                   "kind": "synthetic_smoke", "payload": {"n": 4}}))
        worker.run(once=True, install_signal_handlers=False)
        self.assertEqual(self.store.snapshot()["counts"]["completed"], 1)
        self.assertEqual(self.store.snapshot()["results"][0]["kind"], "synthetic")

    def test_blind_committed_predictions_score_against_registered_truth(self):
        path, value = self.manifest()
        register_dataset(self.store, path)
        packet = blind_packet(path, self.root / "blind")
        mapping_path = self.root / "private-mapping.json"
        mapping_path.write_text(json.dumps({"packet_sha256": packet["packet_sha256"],
                                            "mapping": packet["private_mapping"]}))
        predictions_path = self.root / "predictions.json"
        commit_predictions(predictions_path,
                           [{"trial_id": packet["private_mapping"][0]["trial_id"], "p": 0.8}],
                           packet_sha256=packet["packet_sha256"])
        jid = self.store.enqueue("evaluate_predictions", {
            "input_path": str(predictions_path), "dataset_id": "fixture-v1", "split": "test",
            "truth_mapping_path": str(mapping_path), "bootstrap_samples": 0})
        Worker(self.store).run(once=True, install_signal_handlers=False)
        row = self.store.db.execute("SELECT state,result FROM jobs WHERE id=?", (jid,)).fetchone()
        self.assertEqual(row["state"], "completed")
        self.assertEqual(json.loads(row["result"])["metrics"]["accuracy"], 1)
        self.assertIsNone(json.loads(row["result"])["metrics"]["binomial_test"])

    def test_resumed_scoring_rejects_changed_input_commitment(self):
        prediction_path = self.root / "input.json"
        prediction_path.write_text(json.dumps([{"trial_id": "x", "session_id": "one", "p": 0.8, "y_true": 1}]))
        jid = self.store.enqueue("evaluate_predictions", {"input_path": str(prediction_path),
                                 "consent_basis": "self generated test rows"})
        job = self.store.claim("earlier")
        self.store.checkpoint(jid, job["lease_token"], "input_commitment", "not-the-current-input")
        self.store.retry(jid, job["lease_token"], "simulated restart")
        Worker(self.store).run(once=True, install_signal_handlers=False)
        row = self.store.db.execute("SELECT state,error FROM jobs WHERE id=?", (jid,)).fetchone()
        self.assertEqual(row["state"], "failed")
        self.assertIn("input changed", row["error"])
        self.assertEqual(self.store.snapshot()["results"], [])

    @unittest.skipIf(sys.platform == "win32", "Windows TerminateProcess is not POSIX SIGTERM")
    def test_actual_worker_terminates_and_resumes_saved_trials(self):
        self._actual_worker_interruption(graceful=True)

    def test_actual_worker_crash_recovers_after_lease_expiry(self):
        self._actual_worker_interruption(graceful=False)

    def _actual_worker_interruption(self, *, graceful):
        jid = self.store.enqueue("synthetic_smoke", {"n": 45, "seed": 31, "trial_delay_ms": 30})
        repo = Path(__file__).resolve().parents[1]
        command = [sys.executable, "-m", "livevision", "--state", str(self.path),
                   "worker", "--once", "--lease", "2"]
        process = subprocess.Popen(command, cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                saved = self.store.checkpoints(jid)
                if sum(key.startswith("trial:") for key in saved) >= 3:
                    break
                if process.poll() is not None:
                    self.fail("worker stopped before checkpoints: " + str(process.communicate()))
                time.sleep(0.02)
            else:
                self.fail("worker did not produce checkpoints")
            if graceful:
                process.send_signal(signal.SIGTERM)
            else:
                process.kill()
            out, err = process.communicate(timeout=8)
            interrupted = self.store.db.execute(
                "SELECT state,lease_until,attempts FROM jobs WHERE id=?", (jid,)).fetchone()
            self.assertEqual(interrupted["attempts"], 1)
            if graceful:
                self.assertEqual(process.returncode, 0, (out, err))
                self.assertEqual(interrupted["state"], "queued")
            else:
                self.assertNotEqual(process.returncode, 0, (out, err))
                self.assertEqual(interrupted["state"], "running")
                self.assertIsNotNone(interrupted["lease_until"])
            committed = self.store.checkpoints(jid)
            first = committed["trial:synthetic-000000"]
            if not graceful:
                # The killed process cannot release its lease. Do not edit the DB
                # or reclaim while the lease is valid; wait for normal expiry.
                time.sleep(max(0, interrupted["lease_until"] - time.time()) + 0.1)
            rerun = subprocess.run(command, cwd=repo, capture_output=True, text=True, timeout=10)
            self.assertEqual(rerun.returncode, 0, rerun.stderr)
            row = self.store.db.execute("SELECT state,attempts,result FROM jobs WHERE id=?", (jid,)).fetchone()
            self.assertEqual(row["state"], "completed")
            self.assertEqual(row["attempts"], 2)
            self.assertEqual(json.loads(row["result"])["n"], 45)
            after = self.store.checkpoints(jid)
            self.assertEqual(after["trial:synthetic-000000"], first)
            for key, value in committed.items():
                self.assertEqual(after[key], value, key)
            self.assertEqual(sum(k.startswith("trial:") for k in self.store.checkpoints(jid)), 45)
            self.assertEqual(len(self.store.snapshot()["results"]), 1)
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate(timeout=5)

    def test_read_only_dashboard_and_consistent_backup(self):
        self.store.hypothesis("h", "Original", {"frozen": True})
        destination = self.root / "backup.sqlite3"
        self.store.backup(destination)
        backup = Store(destination, read_only=True)
        try:
            self.assertEqual(backup.snapshot()["hypotheses"][0]["id"], "h")
            with self.assertRaises(sqlite3.OperationalError):
                backup.db.execute("DELETE FROM hypotheses")
        finally:
            backup.close()
        with self.assertRaises(ValueError):
            make_server(self.path, host="0.0.0.0")
        server = make_server(self.path, port=0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        client = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
        try:
            client.request("GET", "/api/state")
            response = client.getresponse()
            self.assertEqual(response.status, 200)
            self.assertEqual(json.loads(response.read())["project"]["name"], "LiveVision Lab")
            client.request("GET", "/cardlab")
            response = client.getresponse()
            self.assertEqual(response.status, 200)
            self.assertIn(b"SYNTHETIC", response.read())
            client.request("POST", "/api/state", "{}")
            response = client.getresponse()
            self.assertEqual(response.status, 405)
            response.read()
        finally:
            client.close()
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
