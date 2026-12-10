import unittest
from basel import *
class Test(unittest.TestCase):
 def test_bank(self):self.assertAlmostEqual(bank()['rwa'],2191374.94);self.assertAlmostEqual(bank()['total'],364154.8);self.assertAlmostEqual(bank()['cet1'],349821.8)
 def test_reported_ratios(self):self.assertEqual(round(bank()['crar']*100,2),16.62);self.assertLess(abs(bank()["cet1_ratio"]*100-15.97),.01)
 def test_current(self):self.assertEqual(exposure()['rwa'],94)
 def test_future(self):self.assertEqual(exposure(ccf=.4)['rwa'],92)
 def test_aa(self):self.assertAlmostEqual(exposure(rw=.3)['rwa'],28.2)
 def test_cash(self):self.assertEqual(exposure(cash=10)['rwa'],84)
 def test_cash_cap(self):self.assertEqual(exposure(cash=100)['adjusted_term'],0)
 def test_zero_ccf(self):self.assertEqual(exposure(ccf=0)['gross'],84)
 def test_full_ccf(self):self.assertEqual(exposure(ccf=1)['gross'],104)
 def test_bad_draw(self):
  with self.assertRaises(ValueError):exposure(drawn=41)
 def test_bad_ccf(self):
  with self.assertRaises(ValueError):exposure(ccf=1.1)
 def test_bad_tax(self):
  with self.assertRaises(ValueError):pricing(tax=1)
 def test_bad_stress(self):
  with self.assertRaises(ValueError):bank(credit_growth=-1)
 def test_stress(self):self.assertGreater(bank()['crar'],bank(50000,.1,.15,.05)['crar']);self.assertFalse(bank(125000,.25,.35,.15)['buffer_screen'])
 def test_injection(self):self.assertAlmostEqual(bank(125000,.25,.35,.15)['capital_injection'],max(0,-bank(125000,.25,.35,.15)['binding_headroom']))
 def test_price(self):self.assertAlmostEqual(pricing(loan_rate=pricing()['required_rate'])['raroc'],.15)
 def test_transition(self):self.assertEqual([x['addback'] for x in transition()],[6000,4500,3000,1500,0]);self.assertAlmostEqual(transition()[-1]['crar'],transition()[-1]['fully_loaded_crar'])
 def test_allocation(self):self.assertAlmostEqual(exposure()['allocation'],11.28)
 def test_sensitivity(self):self.assertEqual(len(summary()['sensitivity']),25)
if __name__=='__main__':unittest.main()
