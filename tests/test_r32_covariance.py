import unittest
from r32_covariance import propagate_covariance, object_moi_uncertainty

class CovarianceTests(unittest.TestCase):
    def test_diagonal_matches_rss(self):
        r=propagate_covariance({"a":1,"b":2},{"a":{"a":4,"b":0},"b":{"a":0,"b":9}})
        self.assertAlmostEqual(r["standard_uncertainty"], math.sqrt(40))
    def test_positive_correlation_increases_difference_uncertainty_for_sign_pattern(self):
        r0=object_moi_uncertainty(0.2,0.1,0)
        rp=object_moi_uncertainty(0.2,0.1,0.8)
        self.assertLess(rp["standard_uncertainty"],r0["standard_uncertainty"])
    def test_negative_correlation_increases_difference_uncertainty(self):
        r0=object_moi_uncertainty(0.2,0.1,0)
        rn=object_moi_uncertainty(0.2,0.1,-0.8)
        self.assertGreater(rn["standard_uncertainty"],r0["standard_uncertainty"])
    def test_rejects_non_psd(self):
        with self.assertRaises(ValueError):
            propagate_covariance({"a":1,"b":1},{"a":{"a":1,"b":2},"b":{"a":2,"b":1}})
    def test_rejects_asymmetry(self):
        with self.assertRaises(ValueError):
            propagate_covariance({"a":1,"b":1},{"a":{"a":1,"b":0},"b":{"a":1,"b":1}})
    def test_rejects_bad_correlation(self):
        with self.assertRaises(ValueError): object_moi_uncertainty(1,1,1.1)

if __name__=="__main__":
    import math
    unittest.main()
