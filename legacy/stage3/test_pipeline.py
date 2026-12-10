import unittest,tempfile,json,csv
from pathlib import Path
import numpy as np
from pd_pipeline import run,bin_values,features,synthetic,read_uci,fit_woe
class TestPD(unittest.TestCase):
    def test_bin_boundaries(self):self.assertEqual(bin_values(np.array([-1,0,1,2,np.nan]),[0,1,2]).tolist(),[0,1,2,3,4])
    def test_invalid_limit(self):
        d,_=synthetic(1000);d['limit'][0]=0;self.assertTrue(np.isnan(features(d)['utilization'][0]));self.assertTrue(np.isnan(features(d)['credit_limit'][0]))
    def test_invalid_label_source(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'wrong.csv';p.write_text('ID,LIMIT_BAL\n1,1000\n');self.assertRaises(ValueError,read_uci,p)
    def test_rebuild(self):
        with tempfile.TemporaryDirectory() as td:
            s=run('synthetic',None,td);self.assertEqual(s['mode'],'synthetic');self.assertEqual(s['checks'],30);self.assertEqual(s['corporate_pd'],'NOT ESTIMATED');self.assertEqual(s['n'],12000)
            original=json.loads(Path('output/summary.json').read_text());self.assertAlmostEqual(s['sample_calibrated'],original['sample_calibrated'],places=8)
            with open(Path(td)/'checks.csv') as f:self.assertTrue(all(r['status']=='PASS' for r in csv.DictReader(f)))
if __name__=='__main__':unittest.main()
