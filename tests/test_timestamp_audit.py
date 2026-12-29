import unittest
from timestamp_audit import audit_ffprobe


def fixture(pts, rate="30/1"):
    return {
        "streams": [{"codec_type": "video", "time_base": "1/1000",
                     "avg_frame_rate": rate}],
        "frames": [{"media_type": "video",
                    "best_effort_timestamp": str(x)} for x in pts]
    }


class TimestampAuditTests(unittest.TestCase):
    def test_constant_cadence(self):
        self.assertEqual(audit_ffprobe(fixture([0,33,66,99,132]))["cadence"],
                         "approximately_cfr")

    def test_single_irregular_interval_detected(self):
        self.assertEqual(audit_ffprobe(fixture([0,33,66,120,153,186]))["cadence"],
                         "irregular_or_vfr")

    def test_large_gap_flagged(self):
        self.assertTrue(audit_ffprobe(fixture([0,33,66,199,232]))[
                        "gap_after_decoded_frame_indices"])

    def test_duplicate_pts_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            audit_ffprobe(fixture([0,33,33,99]))

    def test_nonmonotonic_pts_rejected(self):
        with self.assertRaisesRegex(ValueError, "non-monotonic"):
            audit_ffprobe(fixture([0,66,33,99]))

    def test_missing_pts_rejected(self):
        item = fixture([0,33,66])
        item["frames"][1]["best_effort_timestamp"] = "N/A"
        with self.assertRaisesRegex(ValueError, "missing"):
            audit_ffprobe(item)

    def test_missing_timebase_rejected(self):
        item = fixture([0,33,66])
        del item["streams"][0]["time_base"]
        with self.assertRaisesRegex(ValueError, "time_base"):
            audit_ffprobe(item)

    def test_multiple_video_streams_rejected(self):
        item = fixture([0,33,66])
        item["streams"].append(item["streams"][0])
        with self.assertRaisesRegex(ValueError, "exactly one"):
            audit_ffprobe(item)

    def test_nominal_rate_mismatch_warned(self):
        result = audit_ffprobe(fixture([0,40,80,120], "60/1"))
        self.assertTrue(any("differs" in w for w in result["warnings"]))

    def test_nonvideo_entries_ignored(self):
        item = fixture([0,33,66])
        item["frames"].insert(1, {"media_type": "audio"})
        self.assertEqual(audit_ffprobe(item)["decoded_video_frames"], 3)


if __name__ == "__main__":
    unittest.main()
