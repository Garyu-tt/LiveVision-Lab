import csv
import tempfile
import unittest
from pathlib import Path
from scripts.r34_quantiphy_manifest_audit import audit

class ManifestAuditTests(unittest.TestCase):
    def test_clusters_rows_by_video_and_hides_answers(self):
        rows = [
            ["v1", "lab", "S2MC", "30", "SS", "q1", "prior", "", "1.25"],
            ["v1", "lab", "S2MC", "30", "SD", "q2", "prior", "", "2.50"],
            ["v2", "simulation", "S2SC", "24", "SS", "q1", "prior", "", "3.75"],
        ]
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "data.csv"
            with p.open("w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["video_id","video_source","video_type","fps","inference_type","question","ground_truth_prior","depth_info","ground_truth_posterior"])
                w.writerows(rows)
            result = audit(p)
        self.assertEqual(result["rows"], 3)
        self.assertEqual(result["unique_video_ids"], 2)
        self.assertEqual(result["max_questions_per_video"], 2)
        self.assertEqual(result["source_row_counts"], {"lab": 2, "simulation": 1})
        self.assertFalse(result["ground_truth_values_emitted"])

    def test_duplicate_question_key_and_missing_columns(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "data.csv"
            p.write_text("video_id,video_source,question\nv1,lab,q1\nv1,lab,q1\n", encoding="utf-8")
            result = audit(p)
        self.assertEqual(result["duplicate_video_question_keys"], 1)
        self.assertTrue(result["missing_required_columns"])
        self.assertEqual(result["malformed_rows"], 0)

if __name__ == "__main__":
    unittest.main()
