import unittest,tempfile,pathlib
import numpy as np
from ml_credit import *
class Tests(unittest.TestCase):
 def test_reproducible(self):
  a,b,c=synthetic(100);x,y,z=synthetic(100);np.testing.assert_equal(a,x);np.testing.assert_equal(b,y);np.testing.assert_equal(c,z)
 def test_partition(self):
  _,y,_=synthetic();tr,ca,te=split(y);self.assertEqual([len(tr),len(ca),len(te)],[3600,1200,1200]);self.assertEqual(len(set(tr)|set(ca)|set(te)),6000)
 def test_clean(self):
  x=clean([[0,-2,5,99,-1,0,6,0]]);self.assertTrue(np.isnan(x).all())
 def test_engineer(self):
  x=engineer([[10,1000,2,1,0,1,2,1]]);self.assertEqual(x.shape,(1,9));self.assertAlmostEqual(x[0,2],np.log1p(100))
 def test_perfect_auc(self):self.assertEqual(scores([0,0,1,1],np.array([.1,.2,.8,.9]))['auc'],1)
 def test_confusion(self):
  r=scores([0,0,1,1],np.array([.1,.7,.4,.9]));self.assertEqual([r[k] for k in ['tn','fp','fn','tp']],[1,1,1,1])
 def test_psi_identity(self):self.assertAlmostEqual(psi([.1,.2,.9],[.1,.2,.9]),0)
 def test_psi_shift(self):self.assertGreater(psi([.1,.2,.2],[.7,.8,.9]),0)
 def test_bad_input(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'bad.asc';p.write_text('kredit\n1\n');self.assertRaises(ValueError,load_uci,p)
 def test_reader_fixture(self):
  # Fabricated ASC schema fixture, not genuine historical data.
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'fixture.asc';head=GERMAN+['alter','kredit']+['unused'+str(i) for i in range(11)];p.write_text(' '.join(head)+'\n'+'\n'.join(' '.join(map(str,[12,1000,2,1,0,1,2,1,40,int(i>=300)]+[0]*11)) for i in range(1000)));X,y,a=load_uci(p);self.assertEqual(X.shape,(1000,8));self.assertEqual(sum(y),300)
if __name__=='__main__':unittest.main()
