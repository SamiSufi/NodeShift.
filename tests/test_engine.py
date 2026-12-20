import unittest
from dataclasses import replace
from nodeshift.engine import *
class EngineTests(unittest.TestCase):
    def setUp(self):
        self.base=State(320,18,30,1.3,head(2000,850))
    def test_hydrostatic_units(self):
        self.assertAlmostEqual(head(2000,850),166.71305)
    def test_baseline(self):
        p=solve(self.base)
        self.assertAlmostEqual(p.rate,2114.537417,places=5)
        self.assertAlmostEqual(p.pwf,self.base.outflow(p.rate),places=9)
    def test_zero_friction(self):
        s=replace(self.base,resistance=0)
        self.assertAlmostEqual(solve(s).rate,s.pi*(s.reservoir_bar-s.wellhead_bar-s.head_bar))
    def test_no_flow(self):
        p=solve(replace(self.base,wellhead_bar=300))
        self.assertEqual(p.rate,0);self.assertFalse(p.flowing);self.assertIsNone(p.pwf)
    def test_calibrate_roundtrip(self):
        p=solve(self.base);s=calibrate(p.rate,self.base.reservoir_bar,p.pwf,self.base.wellhead_bar,self.base.head_bar)
        self.assertAlmostEqual(s.pi,self.base.pi);self.assertAlmostEqual(s.resistance,self.base.resistance)
    def test_invalid_pressure(self):
        with self.assertRaises(ValueError):calibrate(1000,320,190,30,self.base.head_bar)
    def test_bad_rate(self):
        with self.assertRaises(ValueError):calibrate(0,320,220,30,self.base.head_bar)
    def test_invalid_state(self):
        with self.assertRaises(ValueError):solve(replace(self.base,resistance=-1))
    def test_nan(self):
        with self.assertRaises(ValueError):solve(replace(self.base,pi=float("nan")))
    def test_matched_cases(self):
        a,b=matched_cases(self.base,.25)
        pa,pb=solve(a),solve(b);p=solve(self.base)
        self.assertAlmostEqual(pa.rate,pb.rate);self.assertAlmostEqual(pa.rate,.75*p.rate)
        self.assertLess(pa.pwf,p.pwf);self.assertGreater(pb.pwf,p.pwf)
    def test_shapley_closure(self):
        c=replace(self.base,reservoir_bar=300,pi=12,resistance=3,wellhead_bar=40)
        values=attribution(self.base,c)
        self.assertAlmostEqual(sum(values.values()),solve(c).rate-solve(self.base).rate,places=8)
    def test_shapley_one_change(self):
        c=replace(self.base,pi=10);vals=attribution(self.base,c)
        self.assertAlmostEqual(vals["pi"],solve(c).rate-solve(self.base).rate)
        for k in FACTORS:
            if k!="pi":self.assertAlmostEqual(vals[k],0)
    def test_shapley_no_flow(self):
        c=replace(self.base,wellhead_bar=400)
        self.assertAlmostEqual(sum(attribution(self.base,c).values()),-solve(self.base).rate)
    def test_constant_head_enforced(self):
        with self.assertRaises(ValueError):attribution(self.base,replace(self.base,head_bar=100))
    def test_replay_endpoints(self):
        c=replace(self.base,pi=10,wellhead_bar=50)
        self.assertEqual(interpolate(self.base,c,0),self.base);self.assertEqual(interpolate(self.base,c,1),c)
    def test_monotonic_constraints(self):
        p=solve(self.base)
        for c in [replace(self.base,pi=9),replace(self.base,resistance=5),replace(self.base,wellhead_bar=40),replace(self.base,reservoir_bar=300)]:
            self.assertLess(solve(c).rate,p.rate)
if __name__=="__main__":unittest.main()
