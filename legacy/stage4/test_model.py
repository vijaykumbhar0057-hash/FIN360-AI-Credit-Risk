import unittest, tempfile, csv
from pathlib import Path
from dataclasses import replace
from lgd_ead import *
class Tests(unittest.TestCase):
    def test_ead_bounds(self):
        for d in (0,20,40):
            for c in (0,.25,.6,1):self.assertTrue(d<=ead(40,d,c)<=40)
    def test_ead_zero_undrawn(self):self.assertEqual(ead(40,40,.5),40)
    def test_ead_accrued(self):self.assertEqual(ead(40,20,.5,2),32)
    def test_invalid(self):
        for args in [(40,41,.5),(40,20,1.1),(40,-1,.5)]:
            with self.assertRaises(ValueError):ead(*args)
    def test_discount(self):self.assertAlmostEqual(pv(110,.1,1),100)
    def test_recovery_cap(self):self.assertLessEqual(model(SCENARIOS[0],market=1000)['term_collateral'],64)
    def test_severe_loss_above_100(self):self.assertGreater(model(SCENARIOS[2])['revolver_lgd'],1)
    def test_monotonic(self):
        rows=[model(s) for s in SCENARIOS];self.assertEqual([r['total_ead'] for r in rows],[89,96,104]);self.assertTrue(rows[0]['total_loss']<rows[1]['total_loss']<rows[2]['total_loss'])
    def test_loss_identity(self):
        for s in SCENARIOS:
            r=model(s);self.assertAlmostEqual(r['total_loss'],r['term_loss']+r['revolver_loss']);self.assertAlmostEqual(r['combined_lgd'],r['total_loss']/r['total_ead'])
    def test_haircut(self):self.assertGreater(model(replace(SCENARIOS[0],haircut=.6))['term_lgd'],model(SCENARIOS[0])['term_lgd'])
    def test_timing(self):self.assertGreater(model(replace(SCENARIOS[0],collateral_year=2,residual_year=3))['term_lgd'],model(SCENARIOS[0])['term_lgd'])
    def test_raw_ccf(self):self.assertEqual(observed_ccf(40,20,32),.6);self.assertIsNone(observed_ccf(40,40,40));self.assertEqual(observed_ccf(40,20,45),1.25)
    def test_zero_exposure(self):self.assertIsNone(model(replace(SCENARIOS[0],drawn=0,ccf=0,term_cost=0,revolver_cost=0),term=0,limit=0)['combined_lgd'])
    def test_workout_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.csv';p.write_text('loan_id,ead,closed,years,recovery,cost\nA,100,YES,1,55,0\nA,100,YES,0,0,5\nB,50,NO,1,0,0\n');r=recovery_dataset(p,.1);self.assertEqual(r['excluded_open'],1);self.assertAlmostEqual(r['default_weighted_lgd'],.55)
if __name__=='__main__':unittest.main()
