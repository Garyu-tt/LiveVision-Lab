import math, unittest
from scripts.r30_trifilar_reference import moi_from_period, period_from_analytic_moi, relative_standard_uncertainty

class R30Tests(unittest.TestCase):
    def test_round_trip(self):
        m,r,L,T=1.425,0.225,1.25,0.87
        self.assertAlmostEqual(period_from_analytic_moi(m,r,L,moi_from_period(m,r,L,T)),T,places=12)
    def test_reject_zero(self):
        with self.assertRaises(ValueError): moi_from_period(1,0,1,1)
    def test_uncertainty(self):
        u={"mass":.01,"radius":.02,"period":.03,"length":.04}
        want=math.sqrt(.01**2+(.04)**2+(.06)**2+.04**2)
        self.assertAlmostEqual(relative_standard_uncertainty(u,{"mass":1,"radius":2,"period":2,"length":1}),want)

if __name__=="__main__": unittest.main()
