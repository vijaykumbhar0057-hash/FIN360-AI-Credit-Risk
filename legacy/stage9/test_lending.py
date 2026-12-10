from contextlib import closing
import unittest,sqlite3
from dataclasses import replace
from lending import *
class Tests(unittest.TestCase):
 def setUp(self): self.a,self.clean,*_=fixtures()
 def test_cap(self): self.assertAlmostEqual(assess(self.a)['capacity'],(26.150998979451913/1.5-2.652-2.4)/.32)
 def test_dscr(self): self.assertAlmostEqual(assess(self.a)['dscr'],.8531579988076443)
 def test_consent(self): self.assertEqual(assess(self.a)['route'],'HOLD_CONSENT')
 def test_clean(self): self.assertEqual(assess(self.clean)['route'],'HUMAN_REVIEW_ONLY')
 def test_routes(self): self.assertEqual([assess(a)['route'] for a in fixtures()],['HOLD_CONSENT','HUMAN_REVIEW_ONLY','HOLD_CONSENT','SPECIALIST_REVIEW','SPECIALIST_REVIEW','SPECIALIST_REVIEW','CREDIT_REWORK','HOLD_EVIDENCE','SPECIALIST_REVIEW','CREDIT_REWORK'])
 def test_no_decision(self): self.assertTrue(all(assess(a)['actual_decision']=='NONE' for a in fixtures()))
 def test_negative_cash(self): self.assertEqual(size((-1,2,3,4,5),.1,1,0,0)[0],0)
 def test_invalid(self): self.assertRaises(ValueError,assess,replace(self.clean,requested=-1))
 def test_invalid_gate(self): self.assertRaises(ValueError,assess,replace(self.clean,gates=('foo',)*10))
 def test_collateral(self): self.assertAlmostEqual(assess(self.a)['net_collateral'],30.64)
 def test_snapshot(self): self.assertAlmostEqual(snapshot()['rwa'],94); self.assertAlmostEqual(snapshot()['raroc'],.05497943562099869)
 def test_pricing(self): self.assertAlmostEqual(snapshot()['required_rate'],.1170132058126212)
 def test_monitor(self): self.assertEqual(monitor(26.15,30.652,.0978,81.77)['watchlist'],'RED_REVIEW')
 def test_audit(self):
  with closing(sqlite3.connect(':memory:')) as db, db:
   init(db);submit(db,self.a);self.assertTrue(verify(db));review(db,'DEMO-AA','DEMO_COMMITTEE','COMMITTEE','REQUEST_EVIDENCE');self.assertTrue(verify(db));db.execute("UPDATE events SET body='tampered' WHERE seq=1");self.assertFalse(verify(db))
 def test_maker_checker(self):
  with closing(sqlite3.connect(':memory:')) as db, db:
   init(db);submit(db,self.a);self.assertRaises(ValueError,review,db,'DEMO-AA','DEMO_MAKER','COMMITTEE','ACKNOWLEDGE_REVIEW');self.assertRaises(ValueError,review,db,'DEMO-AA','DEMO_CHECKER','SENIOR_REVIEWER','REQUEST_EVIDENCE');self.assertRaises(ValueError,review,db,'DEMO-AA','DEMO_COMMITTEE','COMMITTEE','APPROVE')
 def test_duplicate(self):
  with closing(sqlite3.connect(':memory:')) as db, db:
   init(db);submit(db,self.a);self.assertRaises(sqlite3.IntegrityError,submit,db,self.a);self.assertEqual(db.execute('SELECT COUNT(*) FROM events').fetchone()[0],2)
if __name__=='__main__':unittest.main()
