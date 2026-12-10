"""Educational ECL, INR crore. No actual borrower PD or accounting provision.
Python standard library only. Assumptions match supplied Stage 4 workbook baseline.
"""
import math, json, csv, argparse
from pathlib import Path
from dataclasses import dataclass,replace,asdict
@dataclass(frozen=True)
class Scenario:
    name:str; weight:float; pd:tuple; ccf:float; haircut:float; prior:float; sale:float; collateral_t:float; unsecured_rate:float; unsecured_t:float; term_cost:float; rev_cost:float; cost_t:float=.5
SCENARIOS=(Scenario('Base',.6,(.015,.017,.019,.02),.25,.2,5,.05,1,.2,2,1,.5),Scenario('Moderate',.3,(.03,.035,.04,.045),.6,.4,8,.08,2,.1,3,2,1),Scenario('Severe',.1,(.06,.07,.08,.09),1,.65,12,.12,3,0,4,3,1.5))
TERM=(64,48,32,16); LIMIT=40; DRAWN=20; MARKET=70; EIR=.10; ORIG=(.01,)*4

def pv(c,r,t):
    if not all(math.isfinite(x) for x in (c,r,t)) or r<=-1 or t<0: raise ValueError('Invalid discount inputs')
    return c/(1+r)**t

def loss(s,term,rev,rate=EIR,market=MARKET):
    if not all(math.isfinite(x) and x>=0 for x in (term,rev,market,s.prior,s.term_cost,s.rev_cost,s.cost_t,s.collateral_t,s.unsecured_t)) or s.unsecured_t<s.collateral_t or any(not 0<=x<=1 for x in (s.ccf,s.haircut,s.sale,s.unsecured_rate)):raise ValueError('Invalid recovery input')
    secured=min(term,max(0,market*(1-s.haircut)*(1-s.sale)-s.prior))
    tr=pv(secured,rate,s.collateral_t)+pv((term-secured)*s.unsecured_rate,rate,s.unsecured_t)-pv(s.term_cost if term>0 else 0,rate,s.cost_t)
    rr=pv(rev*s.unsecured_rate,rate,s.unsecured_t)-pv(s.rev_cost if rev>0 else 0,rate,s.cost_t)
    return dict(collateral=secured,term_recovery=tr,rev_recovery=rr,term_loss=term-tr,rev_loss=rev-rr,term_lgd=(term-tr)/term if term else None,rev_lgd=(rev-rr)/rev if rev else None)

def curve(s, pd=None, rate=EIR, term=TERM, limit=LIMIT, drawn=DRAWN, market=MARKET):
    q=s.pd if pd is None else tuple(pd)
    if len(q)!=len(term) or not q or not 0<=drawn<=limit or not 0<=s.ccf<=1 or any(not math.isfinite(x) or not 0<=x<=1 for x in q):raise ValueError('Invalid curve or exposure')
    survival=1.; out=[];rev=drawn+(limit-drawn)*s.ccf
    for i,(p,t) in enumerate(zip(q,term),1):
        m=survival*p; end=survival*(1-p); x=loss(s,t,rev,rate,market)
        a=pv(m*x['term_loss'],rate,i);b=pv(m*x['rev_loss'],rate,i)
        out.append(dict(scenario=s.name,year=i,conditional_pd=p,survival_start=survival,marginal_pd=m,survival_end=end,cumulative_pd=1-end,term_ead=t,rev_ead=rev,total_ead=t+rev,**x,discount_factor=1/(1+rate)**i,term_ecl=a,rev_ecl=b,total_ecl=a+b));survival=end
    return out

def stage3(s,rate=EIR):
    # default now; commitment assumed cancelled, no further draw. Not same as Stage 4 default draw.
    x=loss(s,TERM[0],DRAWN,rate);return x['term_loss'],x['rev_loss']

def classify(orig,current,dpd,qualitative,impaired,relative=2,absolute=.02):
    if any(x is None for x in (orig,current,dpd,qualitative,impaired)):return 'NOT ASSESSED'
    if not 0<=orig<=1 or not 0<=current<=1 or dpd<0 or relative<1 or absolute<0:raise ValueError('Invalid staging inputs')
    if impaired or dpd>90:return 'Stage 3'
    if dpd>30 or qualitative or (current>=orig*relative and current-orig>=absolute):return 'Stage 2'
    return 'Stage 1'

def summarize(scenarios=SCENARIOS,rate=EIR):
    if any(not 0<=s.weight<=1 for s in scenarios) or not math.isclose(sum(s.weight for s in scenarios),1,abs_tol=1e-10):raise ValueError('Weights must sum to one')
    rows=[];summ=[]
    for s in scenarios:
        c=curve(s,rate=rate);o=curve(s,ORIG,rate);rows+=c
        a,b=stage3(s,rate)
        summ.append(dict(scenario=s.name,weight=s.weight,pd12=c[0]['marginal_pd'],lifetime_pd=c[-1]['cumulative_pd'],stage1=c[0]['total_ecl'],stage2=sum(r['total_ecl'] for r in c),stage3=a+b,stage1_term=c[0]['term_ecl'],stage2_term=sum(r['term_ecl'] for r in c),stage3_term=a,orig_stage1=o[0]['total_ecl']))
    weighted={k:sum(r['weight']*r[k] for r in summ) for k in summ[0] if k not in ('scenario','weight')}
    return rows,summ,weighted

def sensitivity(mult,severe_weight):
    if mult<0 or not 0<=severe_weight<=1:raise ValueError('Invalid sensitivity')
    ws=((1-severe_weight)*2/3,(1-severe_weight)/3,severe_weight)
    return summarize(tuple(replace(s,weight=w,pd=tuple(min(1,q*mult) for q in s.pd)) for s,w in zip(SCENARIOS,ws)))[2]['stage2']

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',default='output');args=p.parse_args();out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    rows,summ,w=summarize();orig=1-math.prod(1-x for x in ORIG);w['orig_lifetime_pd']=orig;w['illustrative_stage']=classify(orig,w['lifetime_pd'],0,False,False)
    sens=[dict(pd_multiplier=m,severe_weight=v,lifetime_ecl=sensitivity(m,v)) for m in (.5,1,1.5,2,3) for v in (0,.1,.2,.3,.4)]
    for name,data in [('annual',rows),('scenarios',summ),('sensitivity',sens),('assumptions',[asdict(s) for s in SCENARIOS])]:
        with (out/(name+'.csv')).open('w',newline='',encoding='utf-8') as f:writer=csv.DictWriter(f,fieldnames=list(data[0]));writer.writeheader();writer.writerows(data)
    (out/'summary.json').write_text(json.dumps(w,indent=2));print(json.dumps(w,indent=2))
if __name__=='__main__':main()
