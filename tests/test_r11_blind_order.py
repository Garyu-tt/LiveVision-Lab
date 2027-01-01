"""R11 regression: opaque IDs must not preserve source order."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from livevision.dataset import blind_packet, sha256_file

class BlindOrderTests(unittest.TestCase):
    def test_shuffle_before_copy_preserves_truth_mapping_and_hashes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rows = []
            for i in range(6):
                f = root / f"class-{i//3}-{i}.mp4"
                f.write_bytes(f"fixture-{i}".encode())
                rows.append(dict(trial_id=f"source-{i}", session_id="s",
                                 parent_id=f"p-{i}", path=f.name, split="test",
                                 sha256=sha256_file(f), y_true=i//3))
            source = root / "source.json"
            source.write_text(json.dumps(dict(id="order", name="fixture", kind="synthetic",
                consent_basis="self-generated", provenance={"source":"unit-test"}, trials=rows)))
            with patch("livevision.dataset.secrets.SystemRandom") as rng:
                rng.return_value.shuffle.side_effect = lambda selected: selected.reverse()
                result = blind_packet(source, root / "packet")
                rng.return_value.shuffle.assert_called_once()
            public = json.loads(Path(result["packet_path"]).read_text())
            mapping = result["private_mapping"]
            self.assertEqual([r["source_trial_id"] for r in mapping], [r["trial_id"] for r in reversed(rows)])
            self.assertEqual([r["trial_id"] for r in mapping], [r["trial_id"] for r in public["trials"]])
            for item, original, private_row in zip(public["trials"], reversed(rows), mapping):
                self.assertEqual(set(item), {"trial_id", "media_ref"})
                self.assertEqual(private_row["sha256"], original["sha256"])
                self.assertEqual(sha256_file(root / "packet" / item["media_ref"]), private_row["sha256"])
            self.assertTrue(public["metadata_review_required"])
            self.assertEqual(sha256_file(result["packet_path"]), result["packet_sha256"])

if __name__ == "__main__":
    unittest.main()
