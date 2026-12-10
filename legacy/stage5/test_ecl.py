import unittest,math
from dataclasses import replace
from ecl import *
class TestECL(unittest.TestCase):
 def test_probability_mass(self):
  for s in SCENARIOS:
   c=curve(s);self.assertAlmostEqual(sum(x['marginal_pd'] for x in c)+c[-1]['survival_end'],1)
 def test_pd12(self):self.assertAlmostEqual(curve(SCENARIOS[0])[0]['marginal_pd'],.015)
 def test_pd_cumulative(self):self.assertAlmostEqual(curve(SCENARIOS[0])[-1]['cumulative_pd'],1-math.prod(1-q for q in SCENARIOS[0].pd))
 def test_zero_pd(self):self.assertEqual(sum(r['total_ecl'] for r in curve(SCENARIOS[0],[0]*4)),0)
 def test_certain_default(self):self.assertEqual(curve(SCENARIOS[0],[1]*4)[1]['marginal_pd'],0)
 def test_loss_identity(self):
  for s in SCENARIOS:
   for r in curve(s):self.assertAlmostEqual(r['term_loss']+r['rev_loss']+r['term_recovery']+r['rev_recovery'],r['total_ead'])
 def test_base_recovery(self):self.assertAlmostEqual(curve(SCENARIOS[0])[0]['term_recovery'],45.476289476870114)
 def test_undrawn(self):self.assertEqual(curve(SCENARIOS[2])[0]['rev_ead'],40)
 def test_cap_collateral(self):self.assertEqual(curve(SCENARIOS[0])[-1]['collateral'],16)
 def test_negative_recovery(self):self.assertGreater(curve(SCENARIOS[2])[0]['rev_lgd'],1)
 def test_weight_sum(self):
  with self.assertRaises(ValueError):summarize((SCENARIOS[0],))
 def test_invalid_pd(self):
  with self.assertRaises(ValueError):curve(SCENARIOS[0],[-1]*4)
 def test_invalid_ccf(self):
  with self.assertRaises(ValueError):curve(replace(SCENARIOS[0],ccf=1.2))
 def test_stage3(self):self.assertAlmostEqual(sum(stage3(SCENARIOS[0])),84-loss(SCENARIOS[0],64,20)['term_recovery']-loss(SCENARIOS[0],64,20)['rev_recovery'])
 def test_staging(self):
  self.assertEqual(classify(.04,.04,30,False,False),'Stage 1');self.assertEqual(classify(.04,.04,31,False,False),'Stage 2');self.assertEqual(classify(.04,.04,91,False,False),'Stage 3');self.assertEqual(classify(.04,.04,0,False,True),'Stage 3');self.assertEqual(classify(.04,None,0,False,False),'NOT ASSESSED')
 def test_quantitative_sicr(self):self.assertEqual(classify(.04,.09,0,False,False),'Stage 2')
 def test_weighting(self):
  _,s,w=summarize();self.assertAlmostEqual(w['stage2'],sum(r['weight']*r['stage2'] for r in s))
 def test_sensitivity(self):self.assertAlmostEqual(sensitivity(1,.1),summarize()[2]['stage2']);self.assertGreater(sensitivity(2,.1),sensitivity(1,.1));self.assertGreater(sensitivity(1,.3),sensitivity(1,.1))
 def test_stage_lifetime(self):self.assertGreater(summarize()[2]['stage2'],summarize()[2]['stage1'])
if __name__=='__main__':unittest.main()
