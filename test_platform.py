from contextlib import closing
import tempfile,unittest,sqlite3,math,json,shutil
from pathlib import Path
from pipeline import ROOT,build,connect,lending,validate
from analytics import *
class PlatformTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.out=Path(cls.temp.name)/'run';build(ROOT/'source/stage9_master.xlsx',cls.out);cls.db=connect(cls.out/'fin360.sqlite')
 @classmethod
 def tearDownClass(cls):cls.db.close();cls.temp.cleanup()
 def test_source_separation(self):self.assertEqual(metrics(self.db,'corp_snapshot')['actual_pd'],'NOT ESTIMATED');self.assertNotIn('pd_auc',metrics(self.db,'corp_actual'))
 def test_ecl(self):self.assertAlmostEqual(sum(r['weighted_lifetime'] for r in ecl_stress(self.db,1,.1)),4.217465477974479)
 def test_ecl_zero(self):self.assertEqual(sum(r['weighted_lifetime'] for r in ecl_stress(self.db,0,.1)),0)
 def test_ecl_stress(self):self.assertGreater(sum(r['weighted_lifetime'] for r in ecl_stress(self.db,2,.3)),12)
 def test_ead_lgd(self):r=single_loss(.05,64,40,20,.25,49, .1,1);self.assertEqual(r['ead'],89);self.assertAlmostEqual(r['ecl'],.05*40/1.1)
 def test_bad_inputs(self):
  with self.assertRaises(ValueError):single_loss(1.2,64,40,20,.25,49,.1,1)
 def test_threshold(self):r=threshold(self.db,'Gradient boosting',.5);self.assertEqual((r['tn'],r['fp'],r['fn'],r['tp']),(720,85,242,153))
 def test_zero_precision(self):self.assertIsNone(threshold(self.db,'Gradient boosting',1)['precision'])
 def test_bank_stress(self):self.assertAlmostEqual(bank_stress(self.db,50000,.1,.15,.05)['crar'],.130743054394105)
 def test_review(self):
  p=self.out/'workflow/demo.sqlite';copy=self.out/'review.sqlite';shutil.copy2(p,copy);review_demo(copy,'DEMO-AA','COMMITTEE','REQUEST_EVIDENCE')
  with closing(sqlite3.connect(copy)) as db, db:self.assertTrue(lending.verify(db));self.assertEqual(db.execute('SELECT COUNT(*) FROM events').fetchone()[0],23)
 def test_no_approval(self):
  with self.assertRaises(ValueError):review_demo(self.out/'workflow/demo.sqlite','DEMO-AA','COMMITTEE','APPROVE')
 def test_review_tier(self):
  with self.assertRaises(ValueError):review_demo(self.out/'workflow/demo.sqlite','DEMO-AA','SENIOR_REVIEWER','REQUEST_EVIDENCE')
 def test_tamper(self):
  copy=self.out/'tamper.sqlite';shutil.copy2(self.out/'workflow/demo.sqlite',copy)
  with closing(sqlite3.connect(copy)) as db, db:db.execute("UPDATE events SET body='tampered' WHERE seq=1")
  with self.assertRaises(ValueError):review_demo(copy,'DEMO-AA','COMMITTEE','REQUEST_EVIDENCE')
 def test_no_overwrite(self):
  with self.assertRaises(FileExistsError):build(ROOT/'source/stage9_master.xlsx',self.out)
 def test_export(self):self.assertGreater(len(list((self.out/'powerbi').glob('*.csv'))),25)
 def test_weighted_roll(self):self.assertAlmostEqual(self.db.execute("SELECT exposure_rate FROM v_roll_rate WHERE from_bucket='SMA-2' AND to_bucket='NPA'").fetchone()[0],16.87/21.77)
if __name__=='__main__':unittest.main()
