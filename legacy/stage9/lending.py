"""FIN360 Stage 9: local training simulator. No actual lending/identity verification."""
from contextlib import closing
import argparse, csv, json, math, sqlite3, hashlib
from pathlib import Path
from datetime import datetime, timezone
from dataclasses import dataclass, asdict, replace
VERSION='S9-1.0'
GATES=('consent','entity_kyc','ownership_scope','aml_review','credit_information','bank_conduct','financials','project_funding','security','terms_disclosure')
PASS='DEMO VERIFIED'; PENDING='PENDING'; FAIL='REVIEW'
@dataclass(frozen=True)
class Application:
    case_id:str; description:str; requested:float; project_cost:float; contribution:float
    cfads:tuple; rate:float; existing_service:float; revolver_drawn:float; revolver_rate:float
    score:float; coverage:float; critical_missing:int; gates:tuple
    duplicate:bool=False; document_mismatch:bool=False; destination_mismatch:bool=False
    collateral_value:float=70.; haircut:float=.40; prior_claim:float=8.; sale_cost:float=.08
    basis:str='FICTIONAL FIXTURE'

def size(cfads, rate, existing, rev_drawn, rev_rate, hurdle=1.5):
    if len(cfads)!=5 or not all(math.isfinite(x) for x in (*cfads,rate,existing,rev_drawn,rev_rate,hurdle)) or min(rate,existing,rev_drawn,rev_rate)<0 or hurdle<=0: raise ValueError('Invalid sizing inputs')
    fixed=existing+rev_drawn*rev_rate
    caps=[max(0,(cash/hurdle-fixed)/(1/5+rate*(1-i/5))) for i,cash in enumerate(cfads)]
    return min(caps),caps

def assess(a):
    if not a.case_id.startswith('DEMO-') or len(a.gates)!=len(GATES) or any(g not in (PASS,PENDING,FAIL) for g in a.gates): raise ValueError('Only training records with recognized evidence states')
    nums=(a.requested,a.project_cost,a.contribution,a.score,a.coverage,a.collateral_value,a.haircut,a.prior_claim,a.sale_cost)
    if not all(math.isfinite(x) for x in nums) or a.requested<=0 or a.project_cost<=0 or not 0<=a.contribution<=a.project_cost or not 0<=a.coverage<=1 or not 0<=a.score<=100 or a.critical_missing<0 or min(a.collateral_value,a.prior_claim)<0 or not 0<=a.haircut<=1 or not 0<=a.sale_cost<=1: raise ValueError('Invalid application inputs')
    cap,caps=size(a.cfads,a.rate,a.existing_service,a.revolver_drawn,a.revolver_rate)
    fixed=a.existing_service+a.revolver_drawn*a.revolver_rate
    dscr=min(c/(fixed+a.requested*(.2+a.rate*(1-i/5))) for i,c in enumerate(a.cfads))
    funding_gap=a.project_cost-a.contribution
    funding_cap=min(funding_gap,.7*a.project_cost)
    diagnostic_cap=min(a.requested,cap,funding_cap)
    shortfall=max(0,a.project_cost-a.contribution-diagnostic_cap)
    net_collateral=max(0,a.collateral_value*(1-a.haircut)*(1-a.sale_cost)-a.prior_claim)
    reasons=[]
    for key,status in zip(GATES,a.gates):
        if status!=PASS: reasons.append('EVID_'+key.upper()+'_'+('MISSING' if status==PENDING else 'REVIEW'))
    for name,flag in [('DUPLICATE_REFERENCE',a.duplicate),('DOCUMENT_MISMATCH',a.document_mismatch),('DESTINATION_MISMATCH',a.destination_mismatch)]:
        if flag: reasons.append('FLAG_'+name)
    if a.coverage<.9 or a.critical_missing: reasons.append('RATING_INCOMPLETE')
    if a.score<55: reasons.append('SCORE_LOW')
    if dscr<1.5: reasons.append('DSCR_BELOW_HURDLE')
    if abs(a.requested-funding_gap)>1e-8 or a.contribution/a.project_cost<.3: reasons.append('FUNDING_STRUCTURE')
    if diagnostic_cap+1e-8<a.requested: reasons.append('RESIZE_REQUIRED')
    if shortfall>1e-8: reasons.append('FUNDING_SHORTFALL')
    if net_collateral<a.requested: reasons.append('COLLATERAL_GAP_DIAGNOSTIC')
    # Main corporate collateral gate is unverified; other collateral is a synthetic valuation proxy only.
    if a.gates[0]!=PASS: route='HOLD_CONSENT'
    elif a.duplicate or a.document_mismatch or a.destination_mismatch or FAIL in a.gates: route='SPECIALIST_REVIEW'
    elif PENDING in a.gates or 'RATING_INCOMPLETE' in reasons: route='HOLD_EVIDENCE'
    elif any(r in reasons for r in ('SCORE_LOW','DSCR_BELOW_HURDLE','FUNDING_STRUCTURE','RESIZE_REQUIRED','FUNDING_SHORTFALL','COLLATERAL_GAP_DIAGNOSTIC')): route='CREDIT_REWORK'
    else: route='HUMAN_REVIEW_ONLY'
    return dict(case_id=a.case_id,route=route,reason_codes=reasons,requested=a.requested,dscr=dscr,capacity=cap,diagnostic_cap=diagnostic_cap,funding_shortfall=shortfall,net_collateral=net_collateral,collateral_coverage=net_collateral/a.requested,missing=sum(g!=PASS for g in a.gates),reviewer_tier='COMMITTEE' if a.requested>50 else 'SENIOR_REVIEWER',actual_decision='NONE')

def fixtures():
    corp=Application('DEMO-AA','Automotive Axles hypothetical original term request',80,130,50,(26.150998979451913,77.6754934999999,77.6754934999999,77.6754934999999,77.6754934999999),.12,2.652,20,.12,74.28571428571429,.7,3,(PENDING,PENDING,PENDING,PENDING,PENDING,PENDING,PASS,PENDING,PENDING,PENDING),basis='ACTUAL FINANCIALS + HYPOTHETICAL REQUEST')
    clean=Application('DEMO-01','Fictional complete evidence and capacity',20,40,20,(20,20,20,20,20),.10,1,0,0,88,1,0,(PASS,)*10,collateral_value=50,haircut=.2,prior_claim=0,sale_cost=.05)
    def gate(i,status): return tuple(status if j==i else PASS for j in range(10))
    return [corp,clean,replace(clean,case_id='DEMO-02',description='Missing consent',gates=gate(0,PENDING)),replace(clean,case_id='DEMO-03',description='Unresolved AML screening',gates=gate(3,FAIL)),replace(clean,case_id='DEMO-04',description='Duplicate fictional document reference',duplicate=True),replace(clean,case_id='DEMO-05',description='Inconsistent documentary fields',document_mismatch=True),replace(clean,case_id='DEMO-06',description='Insufficient stressed cash flow',cfads=(3,4,4,4,4)),replace(clean,case_id='DEMO-07',description='Incomplete credit evidence',gates=gate(4,PENDING),coverage=.7,critical_missing=2),replace(clean,case_id='DEMO-08',description='Unverified disbursement destination',destination_mismatch=True),replace(clean,case_id='DEMO-09',description='Insufficient collateral proxy',collateral_value=5)]

def snapshot():
    drawn=84; undrawn=20; rwa=drawn+undrawn*.5; capital=rwa*.12; ecl=1.4391902620547072; el=ecl*1.1; fee=.1; funding=drawn*.065; opex=drawn*.0075; pbt=drawn*.1+fee-funding-opex-el; pat=pbt-max(0,pbt)*.25
    return dict(drawn=drawn,undrawn=undrawn,rwa=rwa,capital=capital,ecl_12m=ecl,ecl_lifetime=4.217465477974479,el=el,raroc=pat/capital,required_rate=(capital*.15/.75+funding+opex+el-fee)/drawn,actual_pd='NOT ESTIMATED',scope='Later hypothetical snapshot; do not apply to resized application')

def canon(obj): return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def init(db):
    db.executescript('CREATE TABLE IF NOT EXISTS applications(id TEXT PRIMARY KEY, payload TEXT NOT NULL, result TEXT NOT NULL); CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, body TEXT NOT NULL, prev TEXT NOT NULL, hash TEXT NOT NULL);')
def event(db,case,actor,action,detail):
    prev=db.execute('SELECT hash FROM events ORDER BY seq DESC LIMIT 1').fetchone(); prev=prev[0] if prev else '0'*64
    body=canon(dict(case=case,actor=actor,action=action,detail=detail,time=datetime.now(timezone.utc).isoformat(),version=VERSION)); h=digest(prev+body)
    db.execute('INSERT INTO events(body,prev,hash) VALUES(?,?,?)',(body,prev,h))
def submit(db,a):
    result=assess(a)
    with db:
        db.execute('INSERT INTO applications VALUES(?,?,?)',(a.case_id,canon(asdict(a)),canon(result)))
        event(db,a.case_id,'DEMO_MAKER','SUBMITTED',{'input_hash':digest(canon(asdict(a)))})
        event(db,a.case_id,'RULE_ENGINE','SCREENED',result)
    return result

def review(db,case,actor,role,note):
    if actor not in ('DEMO_CHECKER','DEMO_COMMITTEE') or (actor,role) not in (('DEMO_CHECKER','SENIOR_REVIEWER'),('DEMO_COMMITTEE','COMMITTEE')) or note not in ('REQUEST_EVIDENCE','RETURN_FOR_REWORK','ACKNOWLEDGE_REVIEW'): raise ValueError('Only simulated independent review; no approval operation')
    row=db.execute('SELECT result FROM applications WHERE id=?',(case,)).fetchone()
    if not row: raise ValueError('Unknown case')
    r=json.loads(row[0]);
    if role!=r['reviewer_tier'] and role!='COMMITTEE': raise ValueError('Insufficient simulated review tier')
    with db: event(db,case,actor,'HUMAN_REVIEW_SIMULATED',{'review_action':note,'route_unchanged':r['route']})

def verify(db):
    prev='0'*64
    for body,p,h in db.execute('SELECT body,prev,hash FROM events ORDER BY seq'):
        if p!=prev or digest(p+body)!=h:return False
        prev=h
    return True

def monitor(cfads,service,margin,dso,dpd=None):
    if service<=0: raise ValueError('Debt service must be positive')
    flags=[n for n,test in [('DSCR',cfads/service<1.5),('MARGIN',margin<.1),('DSO',dso>75),('CFADS',cfads<0)] if test]
    return dict(coverage=cfads/service,flags=flags,watchlist='RED_REVIEW' if 'DSCR' in flags else 'AMBER_REVIEW' if flags else 'GREEN_MODEL_ONLY',actual_dpd='NOT ASSESSED',actual_npa='NOT ASSESSED')

def run(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True); path=out/'demo.sqlite'
    if path.exists(): raise FileExistsError('Choose a new output directory; audit records are never overwritten')
    apps=fixtures()
    with closing(sqlite3.connect(path)) as db, db:
        init(db); results=[submit(db,a) for a in apps]; review(db,'DEMO-AA','DEMO_COMMITTEE','COMMITTEE','REQUEST_EVIDENCE'); review(db,'DEMO-01','DEMO_CHECKER','SENIOR_REVIEWER','ACKNOWLEDGE_REVIEW'); assert verify(db)
        events=[dict(seq=s,body=json.loads(b),prev=p,hash=h) for s,b,p,h in db.execute('SELECT * FROM events ORDER BY seq')]
    (out/'applications.json').write_text(json.dumps([asdict(a) for a in apps],indent=2)); (out/'results.json').write_text(json.dumps(results,indent=2)); (out/'audit.json').write_text(json.dumps(events,indent=2)); (out/'snapshot.json').write_text(json.dumps(snapshot(),indent=2)); (out/'monitoring.json').write_text(json.dumps(monitor(26.150998979451913,30.652,.09780284783386647,81.76764330712491),indent=2))
    with (out/'results.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=results[0].keys());w.writeheader();w.writerows(results)
    print(json.dumps({'cases':len(results),'audit_events':len(events),'corporate':results[0],'snapshot':snapshot()},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',default='output_run'); args=p.parse_args();run(args.output)
