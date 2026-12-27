import math
import unittest

from scripts.r31_uncertainty_bounds import (
    VIDEO_MOI_COEFFICIENTS,
    ANALYTIC_PERIOD_COEFFICIENTS,
    independent_rss,
    conservative_linear_bound,
    uncertainty_summary,
)


class R31UncertaintyTests(unittest.TestCase):
    def test_video_moi_known_sensitivities(self):
        u = {"mass": .01, "gravity": .001, "radius": .02, "length": .04, "period": .03}
        expected = math.sqrt(.01**2 + .001**2 + .04**2 + .04**2 + .06**2)
        self.assertAlmostEqual(independent_rss(VIDEO_MOI_COEFFICIENTS, u), expected)

    def test_analytic_period_includes_gravity(self):
        u = {"moi": .015, "length": .04, "mass": .01, "gravity": .002, "radius": .02}
        expected = math.sqrt((.5*.015)**2 + (.5*.04)**2 + (.5*.01)**2 + (.5*.002)**2 + (.02)**2)
        self.assertAlmostEqual(independent_rss(ANALYTIC_PERIOD_COEFFICIENTS, u), expected)

    def test_linear_bound_dominates_rss(self):
        u = {"mass": .01, "gravity": .001, "radius": .02, "length": .04, "period": .03}
        self.assertGreaterEqual(
            conservative_linear_bound(VIDEO_MOI_COEFFICIENTS, u),
            independent_rss(VIDEO_MOI_COEFFICIENTS, u),
        )

    def test_missing_and_invalid_uncertainties_rejected(self):
        with self.assertRaises(ValueError):
            independent_rss({"mass": 1}, {})
        with self.assertRaises(ValueError):
            independent_rss({"mass": 1}, {"mass": -0.1})
        with self.assertRaises(ValueError):
            conservative_linear_bound({"mass": float("nan")}, {"mass": .1})

    def test_summary_labels_assumption(self):
        out = uncertainty_summary({"x": 2}, {"x": .1})
        self.assertAlmostEqual(out["independent_rss_relative_standard_uncertainty"], .2)
        self.assertAlmostEqual(out["conservative_linear_relative_bound"], .2)
        self.assertIn("independent", out["interpretation"])


if __name__ == "__main__":
    unittest.main()
