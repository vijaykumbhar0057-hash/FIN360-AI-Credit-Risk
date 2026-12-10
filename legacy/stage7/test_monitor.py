import unittest
from monitor import *
class TestMonitoring(unittest.TestCase):
 def test_boundaries(self):
  for d,k in [(0,'Current'),(1,'SMA-0'),(30,'SMA-0'),(31,'SMA-1'),(60,'SMA-1'),(61,'SMA-2'),(90,'SMA-2'),(91,'NPA'),(None,'Unknown')]:self.assertEqual(bucket(d),k)
 def test_invalid_dpd(self):
  with self.assertRaises(ValueError):bucket(-1)
 def test_count(self):self.assertEqual(len(records()),120)
 def test_reproducibility(self):self.assertEqual(records(),records())
 def test_unique(self):self.assertEqual(len({r['id'] for r in records()}),120)
 def test_bank_movement(self):
  for _,o,a,r,w,s,c in MOVEMENT:self.assertAlmostEqual(o+a-r-w-s,c,places=6)
 def test_matrix(self):
  q=summary()
  for key in ['roll','migration']:self.assertEqual(sum(map(sum,q[key])),120)
 def test_matrix_probability(self):
  for key in ['rollp','migrationp']:
   for r in summary()[key]:
    if r[0] is not None:self.assertAlmostEqual(sum(r),1)
 def test_npa_absorbing(self):
  for r in records():
   h=[x for x in r['mob'] if x is not None]
   if 105 in h:self.assertTrue(all(x==105 for x in h[h.index(105):]))
 def test_vintage(self):
  for row in vintage(records()):
   a=[x for x in row if x is not None];self.assertEqual(a,sorted(a))
  self.assertIsNone(vintage(records())[-1][1])
 def test_exposures(self):
  q=summary();self.assertAlmostEqual(sum(p+n for _,p,n in q['exposures']),q['gross']);self.assertAlmostEqual(sum(n for _,p,n in q['exposures']),q['npa'])
 def test_stress_balance(self):
  for t in summary()['totals']:
   self.assertAlmostEqual(t['closing_npa'],t['opening_npa']+t['new_default']-t['cures']-t['recovery']-t['writeoff']);self.assertAlmostEqual(t['closing_gross'],t['performing']+t['opening_npa']-t['recovery']-t['writeoff'])
 def test_stress_order(self):
  q=summary();self.assertLess(q['totals'][0]['expected_new_loss'],q['totals'][2]['expected_new_loss'])
 def test_invalid_stress(self):
  with self.assertRaises(ValueError):stress(summary()['exposures'],('bad',1,0,.8,.8,.8))
if __name__=='__main__':unittest.main()
