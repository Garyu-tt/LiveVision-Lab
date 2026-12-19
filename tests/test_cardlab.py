"""Synthetic observation invariance; no connection to a game service."""
import importlib.util
import json
import tempfile
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path

from livevision.cardlab import (Card, Scene, World, eight_deck_inventory,
    face_up_components, observation_for_world, pixel_sha256,
    render_observation, run_null_suite, RULES_SCOPE)


class InventoryTests(unittest.TestCase):
    def test_inventory_has_eight_copies_of_52_faces(self):
        inventory = eight_deck_inventory()
        self.assertEqual(len(inventory), 416)
        self.assertEqual(len(set(inventory)), 416)
        self.assertEqual(set(Counter((c.rank, c.suit) for c in inventory).values()), {8})
        self.assertEqual(RULES_SCOPE["S17"]["status"], "not_executed")
        self.assertEqual(RULES_SCOPE["natural_3_to_2"]["status"], "not_executed")


@unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow is an optional observation-rendering dependency")
class ObservationTests(unittest.TestCase):
    def test_hidden_face_changes_leave_pixels_identical(self):
        scene = Scene(perspective=.35, occlusion=.4, brightness=.8, blur=.5, jpeg_quality=45)
        black = observation_for_world(World(scene, Card("A", "S")))
        red = observation_for_world(World(scene, Card("K", "H", 7)))
        self.assertEqual(pixel_sha256(black), pixel_sha256(red))
        self.assertEqual(black.tobytes(), red.tobytes())
        self.assertEqual(black.info, {})

    def test_visible_face_is_a_positive_signal_control(self):
        base = Scene()
        changed = replace(base, public_cards=(Card("K", "S"), Card("9", "C"), Card("2", "D")))
        self.assertNotEqual(pixel_sha256(render_observation(base)), pixel_sha256(render_observation(changed)))

    def test_scene_controls_change_observation_and_replay_is_deterministic(self):
        base = Scene()
        checksum = pixel_sha256(render_observation(base))
        self.assertEqual(checksum, pixel_sha256(render_observation(base)))
        for condition in (dict(step=1), dict(perspective=.35), dict(occlusion=.5),
                          dict(brightness=.6), dict(blur=1), dict(jpeg_quality=45)):
            with self.subTest(condition=condition):
                self.assertNotEqual(checksum, pixel_sha256(render_observation(replace(base, **condition))))

    def test_fixed_detector_success_and_documented_low_light_failure(self):
        self.assertEqual(len(face_up_components(render_observation(Scene()))), 3)
        self.assertEqual(len(face_up_components(render_observation(Scene(step=0)))), 0)
        # This is an intentional failure diagnostic, not hidden-state inference.
        self.assertEqual(len(face_up_components(render_observation(Scene(brightness=.35)))), 0)

    def test_actual_png_pairs_and_separate_truth_manifest(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "suite"
            report = run_null_suite(root, n_pairs=4, hidden_seed=17)
            self.assertEqual(report["pixel_equal_pairs"], 4)
            self.assertEqual(report["png_byte_equal_pairs"], 4)
            self.assertTrue(report["all_pairs_pass"])
            self.assertTrue(report["all_png_metadata_empty"])
            self.assertEqual(report["evidence_kind"], "SYNTHETIC")
            self.assertEqual(report["constant_probability_baseline"]["accuracy"], .5)
            self.assertIsNone(report["constant_probability_baseline"]["binomial_test"])
            public = json.loads((root / "observations" / "manifest.json").read_text())
            self.assertEqual(len(public["observations"]), 8)
            self.assertNotIn("seed", json.dumps(public))
            self.assertNotIn("hidden_card", json.dumps(public))
            self.assertNotIn("y_true", json.dumps(public))
            self.assertTrue((root / "private_truth.json").exists())
            for entry in public["observations"]:
                with Image.open(root / "observations" / entry["file"]) as image:
                    self.assertEqual(image.info, {})


if __name__ == "__main__":
    unittest.main()
