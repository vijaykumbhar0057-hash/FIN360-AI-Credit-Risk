"""Scenario-only exposure and discounted recovery model; all money in INR crore.
No borrower-specific PD/LGD/EAD estimates; no regulatory CCF claim.
"""
from dataclasses import dataclass, asdict
import math, csv, json, argparse
from pathlib import Path

@dataclass(frozen=True)
class Scenario:
    name: str
    drawn: float
    ccf: float
    haircut: float
    prior: float
    sale_cost_rate: float
    collateral_year: float
    residual_rate: float
    residual_year: float
    discount: float
    term_cost: float
    revolver_cost: float
    cost_year: float = .5

SCENARIOS = [Scenario('Base',20,.25,.20,5,.05,1,.20,2,.10,1,.5),
             Scenario('Moderate',20,.60,.40,8,.08,2,.10,3,.12,2,1),
             Scenario('Severe',20,1,.65,12,.12,3,0,4,.15,3,1.5)]

def ead(limit,drawn,ccf,accrued=0):
    if not all(math.isfinite(x) for x in (limit,drawn,ccf,accrued)) or not (0<=drawn<=limit and 0<=ccf<=1 and accrued>=0):
        raise ValueError('Invalid exposure inputs')
    return drawn+(limit-drawn)*ccf+accrued

def pv(amount,rate,years):
    if not all(math.isfinite(x) for x in (amount,rate,years)) or rate<0 or years<0: raise ValueError('Invalid discount inputs')
    return amount/(1+rate)**years

def model(s,term=64,limit=40,market=70):
    if not all(math.isfinite(x) for x in (term,market,s.prior,s.term_cost,s.revolver_cost)) or min(term,market,s.prior,s.term_cost,s.revolver_cost)<0:raise ValueError('Negative or nonfinite input')
    if any(not 0<=x<=1 for x in (s.haircut,s.sale_cost_rate,s.residual_rate)):raise ValueError('Invalid haircut, sale cost or recovery rate')
    if s.residual_year<s.collateral_year:raise ValueError('Residual recovery must follow collateral sale')
    rev=ead(limit,s.drawn,s.ccf)
    gross=market*(1-s.haircut); sale=gross*s.sale_cost_rate
    available=max(0,gross-sale-s.prior); secured=min(term,available)
    residual=(term-secured)*s.residual_rate; unsecured=rev*s.residual_rate
    term_pv=pv(secured,s.discount,s.collateral_year)+pv(residual,s.discount,s.residual_year)-pv(s.term_cost,s.discount,s.cost_year)
    rev_pv=pv(unsecured,s.discount,s.residual_year)-pv(s.revolver_cost,s.discount,s.cost_year)
    total=term+rev; loss=total-term_pv-rev_pv
    return dict(scenario=s.name,term_ead=term,revolver_ead=rev,total_ead=total,undrawn=limit-s.drawn,incremental_draw=(limit-s.drawn)*s.ccf,stressed_collateral=gross,sale_cost=sale,available_collateral=available,term_collateral=secured,term_residual_recovery=residual,revolver_recovery=unsecured,pv_term_recovery=term_pv,pv_revolver_recovery=rev_pv,term_loss=term-term_pv,revolver_loss=rev-rev_pv,total_loss=loss,term_lgd=(term-term_pv)/term if term else None,revolver_lgd=(rev-rev_pv)/rev if rev else None,combined_lgd=loss/total if total else None)

def observed_ccf(limit,drawn_at_observation,drawn_at_default):
    """Raw realized CCF, not clipped. Principal-only consistent balances; undefined if no undrawn commitment."""
    if not all(math.isfinite(x) for x in (limit,drawn_at_observation,drawn_at_default)) or not 0<=drawn_at_observation<=limit or drawn_at_default<0:raise ValueError('Bad observation')
    return (drawn_at_default-drawn_at_observation)/(limit-drawn_at_observation) if limit>drawn_at_observation else None

def recovery_dataset(path,rate):
    """Normalized actual workout CSV: loan_id,ead,closed,years,recovery,cost.
    One row per cash flow; same EAD per loan, closed flag YES/NO. Currency consistent.
    User must map source fields, ensure default definition, time zero, full workout cashflows.
    Open workouts excluded and counted, not silently treated as zero recovery.
    """
    groups={}
    with open(path,newline='',encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            k=r['loan_id']; e=float(r['ead']); flag=r['closed'].upper(); y=float(r['years']); rec=float(r['recovery']); cost=float(r['cost'])
            if not k or flag not in ('YES','NO') or not all(math.isfinite(x) for x in (e,y,rec,cost)) or e<=0 or min(y,rec,cost)<0:raise ValueError('Invalid workout row')
            g=groups.setdefault(k,{'ead':e,'closed':flag,'net_pv':0.})
            if g['ead']!=e or g['closed']!=flag:raise ValueError('Inconsistent loan metadata')
            g['net_pv']+=pv(rec-cost,rate,y)
    out=[dict(loan_id=k,ead=v['ead'],net_pv=v['net_pv'],lgd=1-v['net_pv']/v['ead']) for k,v in groups.items() if v['closed']=='YES']
    if not out:raise ValueError('No closed workout records')
    return {'closed':len(out),'excluded_open':len(groups)-len(out),'default_weighted_lgd':sum(r['lgd'] for r in out)/len(out),'ead_weighted_lgd':sum(r['ead']*r['lgd'] for r in out)/sum(r['ead'] for r in out),'loans':out,'warning':'Closed-workout sample only; selection bias and representativeness require review. Source validity is user responsibility.'}

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',default='output');p.add_argument('--workouts');p.add_argument('--rate',type=float,default=.10);a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    rows=[model(s) for s in SCENARIOS]
    for name,data in [('scenarios',rows),('assumptions',[asdict(s) for s in SCENARIOS]),('ead_sensitivity',[dict(drawn=d,ccf=c,ead=ead(40,d,c)) for d in (0,10,20,30,40) for c in (0,.25,.5,.75,1)]),('lgd_sensitivity',[dict(haircut=h,delay=t,lgd=model(Scenario(**{**asdict(SCENARIOS[0]),'haircut':h,'collateral_year':t,'residual_year':t+1}))['term_lgd']) for h in (0,.2,.4,.6,.8) for t in (1,2,3,4,5)])]:
        with (out/(name+'.csv')).open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    if a.workouts:
        result=recovery_dataset(a.workouts,a.rate);(out/'workout_results.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
