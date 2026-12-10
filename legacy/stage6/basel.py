"""FIN360 Stage 6: consolidated bank snapshot + fictional exposure. Standard library only."""
import math,csv,json,argparse
from pathlib import Path
BANK={'gross_cet1':369287.56,'deductions':19465.76,'at1':0,'tier2':14333,'credit_rwa':1904333.33,'market_rwa':66808.64,'op_rwa':220232.97,'leverage_exposure':3389511.75}
MINIMUM=(.055,.07,.09); BUFFER=.025+.002; TARGET=tuple(x+BUFFER for x in MINIMUM)
STRESS=[('Base',0,0,0,0),('Moderate',50000,.10,.15,.05),('Severe',125000,.25,.35,.15)]
EXPOSURES=[('Current unrated',.5,1,0),('Current conservative',.5,1.5,0),('Current eligible AA example',.5,.3,0),('Future unrated',.4,1,0),('Future conservative',.4,1.5,0),('Future eligible AA base example',.4,.2,0),('Future AA ODR uplift example',.4,.5,0),('Current eligible cash example',.5,1,10),('Future eligible cash example',.4,1,10)]
def check_finite(*xs):
    if not all(math.isfinite(x) for x in xs): raise ValueError('nonfinite input')
def bank(loss=0,credit_growth=0,market_growth=0,op_growth=0,addback=0):
    check_finite(loss,credit_growth,market_growth,op_growth,addback)
    if loss<0 or addback<0 or min(credit_growth,market_growth,op_growth)<=-1:raise ValueError('invalid stress')
    cet=BANK['gross_cet1']-BANK['deductions']-loss+addback; t1=cet+BANK['at1']; total=t1+BANK['tier2']; cr=BANK['credit_rwa']*(1+credit_growth); mr=BANK['market_rwa']*(1+market_growth); op=BANK['op_rwa']*(1+op_growth); rwa=cr+mr+op
    ratios=(cet/rwa,t1/rwa,total/rwa); head=tuple(c-rwa*t for c,t in zip((cet,t1,total),TARGET));
    return dict(cet1=cet,tier1=t1,total=total,credit_rwa=cr,market_rwa=mr,op_rwa=op,rwa=rwa,cet1_ratio=ratios[0],tier1_ratio=ratios[1],crar=ratios[2],cet1_headroom=head[0],tier1_headroom=head[1],total_headroom=head[2],binding_headroom=min(head),capital_injection=max(0,-min(head)),buffer_screen=all(a>=b for a,b in zip(ratios,TARGET)),hard_screen=all(a>=b+.002 for a,b in zip(ratios,MINIMUM)))
def exposure(term=64,drawn=20,limit=40,ccf=.5,rw=1,cash=0,h_e=0,h_c=0,h_fx=0):
    check_finite(term,drawn,limit,ccf,rw,cash,h_e,h_c,h_fx)
    if min(term,drawn,limit,cash,rw,h_e,h_c,h_fx)<0 or drawn>limit or not 0<=ccf<=1 or h_c+h_fx>1:raise ValueError('invalid exposure')
    undrawn=limit-drawn; cea=undrawn*ccf; rev=drawn+cea; gross=term+rev; adjusted_term=max(0,term*(1+h_e)-cash*(1-h_c-h_fx)); rwa=(adjusted_term+rev)*rw
    return dict(term=term,drawn=drawn,undrawn=undrawn,ccf=ccf,cea=cea,rev=rev,gross=gross,cash=cash,adjusted_term=adjusted_term,rw=rw,rwa=rwa,capital_min=rwa*.09,capital_target=rwa*TARGET[2],allocation=rwa*.12)
def pricing(rwa=94,drawn=84,undrawn=20,loan_rate=.1,funding=.065,fee=.005,opex=.0075,el=1.4391902620547072*1.1,tax=.25,allocation_rate=.12,hurdle=.15):
    check_finite(rwa,drawn,undrawn,loan_rate,funding,fee,opex,el,tax,allocation_rate,hurdle)
    if min(rwa,drawn,allocation_rate)<=0 or min(undrawn,loan_rate,funding,fee,opex,el,hurdle)<0 or not 0<=tax<1:raise ValueError('invalid pricing input')
    capital=rwa*allocation_rate; interest=drawn*loan_rate; fees=undrawn*fee; cost=drawn*funding; ops=drawn*opex; pre=interest+fees-cost-ops-el; after=pre-max(0,pre)*tax
    price=(hurdle*capital/(1-tax)+cost+ops+el-fees)/drawn
    return dict(capital=capital,interest=interest,fee_income=fees,funding_cost=cost,opex=ops,expected_loss=el,pre_tax=pre,after_tax=after,raroc=after/capital,required_rate=price,spread=price-funding,economic_profit=after-hurdle*capital)
def transition(gross=10000,tax=.25,rwa_change=-.02):
    check_finite(gross,tax,rwa_change)
    if gross<0 or not 0<=tax<1 or rwa_change<=-1:raise ValueError('invalid transition')
    net=gross*(1-tax)
    # isolated total RWA overlay, not inferred from new corporate weights
    return [dict(year=y,fraction=f,net_adjustment=net,addback=net*f,**{'cet1':bank(net,rwa_change,rwa_change,rwa_change,net*f)['cet1'],'crar':bank(net,rwa_change,rwa_change,rwa_change,net*f)['crar'],'cet1_ratio':bank(net,rwa_change,rwa_change,rwa_change,net*f)['cet1_ratio'],'fully_loaded_crar':bank(net,rwa_change,rwa_change,rwa_change)['crar']}) for y,f in zip(['2027-28','2028-29','2029-30','2030-31','2031-32'],[.8,.6,.4,.2,0])]
def summary():
    return {'bank':bank(),'stress':[dict(scenario=n,**bank(l,c,m,o)) for n,l,c,m,o in STRESS],'exposures':[dict(scenario=n,**exposure(ccf=c,rw=w,cash=k)) for n,c,w,k in EXPOSURES],'pricing':[dict(scenario=n,**pricing(rwa=exposure(ccf=c,rw=w,cash=k)['rwa'])) for n,c,w,k in EXPOSURES],'transition':transition(),'sensitivity':[dict(loss=l,credit_growth=g,crar=bank(l,g,0,0)['crar'],headroom=bank(l,g,0,0)['binding_headroom']) for l in [0,25000,50000,100000,150000] for g in [0,.05,.10,.20,.30]]}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',default='output');a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True);s=summary();(out/'summary.json').write_text(json.dumps(s,indent=2));
    for k,v in s.items():
        rows=v if isinstance(v,list) else [v]
        with (out/(k+'.csv')).open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(json.dumps({'bank':s['bank'],'stress':s['stress'],'pricing':s['pricing'][0],'transition':s['transition']},indent=2))
