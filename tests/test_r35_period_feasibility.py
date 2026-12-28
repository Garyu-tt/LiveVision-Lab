import unittest
from r35_period_feasibility import elliptic_k_agm, pendulum_period, feasibility

class PeriodFeasibilityTests(unittest.TestCase):
    def test_zero_amplitude_matches_small_angle_limit(self):
        self.assertAlmostEqual(pendulum_period(.2,0),2*3.141592653589793*(.2/9.80665)**.5,places=12)
    def test_amplitude_increases_period(self):
        self.assertGreater(pendulum_period(.2,.03),pendulum_period(.2,.02))
    def test_period_ranges_do_not_overlap(self):
        r=feasibility()
        self.assertGreater(r["minimum_period_gap_s"],.35)
    def test_capture_contains_at_least_four_cycles(self):
        self.assertGreater(feasibility()["minimum_cycles_in_capture"],4)
    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError): pendulum_period(.2,.2)
        with self.assertRaises(ValueError): pendulum_period(-1,.02)
    def test_invalid_modulus_rejected(self):
        with self.assertRaises(ValueError): elliptic_k_agm(1.0)

if __name__=="__main__": unittest.main()
