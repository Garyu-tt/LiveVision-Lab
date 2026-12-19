"""Known-signal checks for the physical measurement pipeline."""
import unittest
import tempfile
from pathlib import Path
import numpy as np
from livevision.vision import (orange_ball_track, ball_motion_summary,
                               canonical_ball_frames, frame_difference_features,
                               probe_video)


class VisionTests(unittest.TestCase):
    def test_log_contraction_recovers_known_rate_and_scale(self):
        time = np.arange(60)/60
        radius = 30*np.maximum(1, 1.4*np.exp(-2*time))
        track = {"radius": radius, "center": np.tile([60.,60.], (60,1))}
        first = ball_motion_summary(track, 60)
        scaled = ball_motion_summary({**track,"radius": radius*3}, 60)
        self.assertAlmostEqual(first["window_initial_contraction_per_s"], 2, places=10)
        self.assertAlmostEqual(scaled["window_initial_contraction_per_s"], 2, places=10)

    def test_detector_rejects_gray_background_and_distant_speck(self):
        yy, xx = np.mgrid[:120,:160]
        frame = np.full((120,160,3), 110, np.uint8)
        circle = (xx-80)**2+(yy-60)**2 <= 20**2
        frame[circle] = [240,160,30]
        frame[2:4,2:4] = [240,160,30]
        result = orange_ball_track(frame[None])
        self.assertAlmostEqual(result["center"][0,0],80,delta=1)
        self.assertAlmostEqual(result["center"][0,1],60,delta=1)
        self.assertAlmostEqual(result["radius"][0],20,delta=2)

    def test_missing_detection_is_not_replaced_by_guess(self):
        with self.assertRaises(ValueError):
            ball_motion_summary({"radius": np.array([3., np.nan, 2.])},60)

    def test_first_canonical_frame_has_no_absolute_scale_cue(self):
        time = np.arange(60)/60
        frames = np.zeros((60,120,120,3),dtype=np.uint8)
        outputs=[]
        for scale,rate in [(30,2),(50,3)]:
            track={"radius":scale*np.maximum(1,1.4*np.exp(-rate*time)),
                   "center":np.tile([60.,60.],(60,1))}
            summary=ball_motion_summary(track,60)
            outputs.append(canonical_ball_frames(frames,track,summary)[0])
        np.testing.assert_array_equal(outputs[0],outputs[1])

    def test_frozen_frame_has_zero_motion(self):
        frame=np.arange(12*12*3,dtype=np.uint8).reshape(12,12,3)
        measured=frame_difference_features(np.stack([frame]*8))
        self.assertEqual(measured["mean_abs_frame_difference"],0)
        self.assertEqual(measured["p95_abs_frame_difference"],0)

    def test_remote_url_and_playlist_rejected_before_decode(self):
        with self.assertRaises(ValueError):
            probe_video("https://example.invalid/video.mp4")
        with tempfile.TemporaryDirectory() as temp:
            playlist=Path(temp)/"playlist.m3u8"
            playlist.write_text("#EXTM3U\nhttps://example.invalid/segment.ts\n")
            with self.assertRaises(ValueError):
                probe_video(playlist)


if __name__ == "__main__":
    unittest.main()
