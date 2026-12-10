"""Score a single illustrative retail account using a fitted JSON model.
This is not an Automotive Axles score. Null marks missing; model mode is printed.
"""
import argparse,json
from pathlib import Path
from pd_pipeline import bin_values,sigmoid,NAMES
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--model',default='output/model.json');p.add_argument('--values',default='{"recent_status":1,"earlier_delays":2,"utilization":0.7,"payment_ratio":0.15,"credit_limit":100000}');a=p.parse_args();m=json.loads(Path(a.model).read_text());v=json.loads(a.values)
if set(v)!=set(NAMES):raise ValueError('Exactly the five engineered predictors required')
z=m['intercept'];reasons=[]
for name in NAMES:
    x=float(v[name]) if v[name] is not None else np.nan;idx=int(bin_values(np.array([x]),m['edges'][name])[0]);w=m['woe'][name][idx];effect=w*m['coefficients'][name];z+=effect;reasons.append(dict(feature=name,woe=w,log_odds_contribution=effect))
print(json.dumps(dict(mode=m['mode'],scope='next-month retail only',raw_pd=float(sigmoid(z)),calibrated_pd=float(sigmoid(m['calibration_intercept']+m['calibration_slope']*z)),explanation=reasons),indent=2))
