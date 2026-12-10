"""FIN360 stage 7. All loan-level records are fictional; no corporate PD inferred."""
import csv,json,random,argparse,math
from pathlib import Path
BUCKETS=['Current','SMA-0','SMA-1','SMA-2','NPA']; GRADES=['G1','G2','G3','G4','G5','D']; SECTORS=['Manufacturing','Trade','Services','Real estate']
BANK=[('Sep 2025',23849.66,5827,.0158,.0039,.75,.0164,.0041),('Jun 2026',23846.59,5908.27,.0138,.0035,.747,.0142,.0036),('Sep 2026',23335.24,5706.22,.012,.003,.75,.0123,.0031)]
MOVEMENT=[('FY26',24166,19147,11492,8424,345,23052),('Q2 FY26',24733,5034,3648,2263,6,23850),('Q1 FY27',23052,5552,2845,1673,239,23847),('Q2 FY27',23847,4833,3620,1592,133,23335)]
SECTOR_ACTUAL=[('Retail finance',.376),('Services-finance',.071),('Wholesale/retail trade',.069),('Banks',.061),('Services-non finance',.049),('Electronics & engineering',.041),('Construction',.032),('Petroleum/petrochemicals',.032),('Infrastructure',.030),('Real estate',.028)]
PD=[.02,.03,.015,.04]; LGD=[.4,.45,.35,.5]
STRESS=[('Base',1,0,.15,.10,.08),('Moderate',2,.10,.08,.06,.10),('Severe',4,.20,.03,.03,.12)]
DPD=[0,15,45,75,105]
# Fictional monthly transition probabilities; NPA absorbing; no actual cure inference.
TRANS=[[.84,.16,0,0,0],[.45,.25,.30,0,0],[.15,.25,.25,.35,0],[.04,.11,.15,.25,.45],[0,0,0,0,1]]
def bucket(dpd):
    if dpd is None:return 'Unknown'
    if not isinstance(dpd,int) or dpd<0:raise ValueError('DPD must be nonnegative integer')
    return BUCKETS[0 if dpd==0 else 1 if dpd<=30 else 2 if dpd<=60 else 3 if dpd<=90 else 4]
def records(seed=360):
    rng=random.Random(seed); out=[]
    for cohort in (1,4,6,8):
        for i in range(30):
            sector=SECTORS[rng.randrange(4)]; amt=round(rng.uniform(1,20),2); state=0; history=[0]; grades=[rng.randrange(3)]
            for m in range(1,10-cohort):
                state=rng.choices(range(5),weights=TRANS[state])[0]; history.append(DPD[state]); prev=grades[-1]
                grades.append(5 if state==4 else max(0,min(4,prev+rng.choices([-1,0,1],weights=[2,6,2+state])[0])))
            first=next((i for i,x in enumerate(history) if x>30),99)
            out.append(dict(id=f'SYN-{len(out)+1:03d}',sector=sector,cohort=cohort,balance=amt,mob=history+[None]*(9-len(history)),first=first,aug=history[8-cohort],sep=history[9-cohort],aug_grade=GRADES[grades[8-cohort]],sep_grade=GRADES[grades[9-cohort]]))
    return out

def matrix(rows,a,b,labels):
    counts=[[sum(a(x)==i and b(x)==j for x in rows) for j in labels] for i in labels]
    return counts,[[v/sum(r) if sum(r) else None for v in r] for r in counts]
def vintage(rows):
    return [[(sum(x['first']<=m for x in rows if x['cohort']==c)/sum(x['cohort']==c for x in rows)) if m<=9-c else None for m in range(1,9)] for c in (1,4,6,8)]
def stress(exposures,scenario):
    name,mult,add,cure,rec,wo=scenario
    if mult<0 or not 0<=add<=1 or min(cure,rec,wo)<0 or cure+rec+wo>1:raise ValueError('invalid stress')
    rows=[]
    for (sector,perf,npa),p,l in zip(exposures,PD,LGD):
        pd=min(1,p*mult); lgd=min(1,l+add); default=perf*pd; cures=npa*cure; recoveries=npa*rec; writeoff=npa*wo; end=npa+default-cures-recoveries-writeoff; gross=perf+npa-recoveries-writeoff
        rows.append(dict(scenario=name,sector=sector,performing=perf,opening_npa=npa,pd=pd,lgd=lgd,new_default=default,cures=cures,recovery=recoveries,writeoff=writeoff,closing_npa=end,closing_gross=gross,expected_new_loss=default*lgd))
    return rows

def summary():
    r=records(); roll,rollp=matrix(r,lambda x:bucket(x['aug']),lambda x:bucket(x['sep']),BUCKETS); mig,migp=matrix(r,lambda x:x['aug_grade'],lambda x:x['sep_grade'],GRADES)
    exposures=[(s,sum(x['balance'] for x in r if x['sector']==s and bucket(x['sep'])!='NPA'),sum(x['balance'] for x in r if x['sector']==s and bucket(x['sep'])=='NPA')) for s in SECTORS]
    allstress=[x for sc in STRESS for x in stress(exposures,sc)]
    totals=[]
    for sc in STRESS:
        rs=[x for x in allstress if x['scenario']==sc[0]]; t={k:sum(x[k] for x in rs) for k in ('performing','opening_npa','new_default','cures','recovery','writeoff','closing_npa','closing_gross','expected_new_loss')};t.update(scenario=sc[0],closing_ratio=t['closing_npa']/t['closing_gross']);totals.append(t)
    gross=sum(x['balance'] for x in r); npa=sum(x['balance'] for x in r if bucket(x['sep'])=='NPA')
    return dict(records=r,roll=roll,rollp=rollp,migration=mig,migrationp=migp,vintage=vintage(r),exposures=exposures,stress=allstress,totals=totals,gross=gross,npa=npa,npa_ratio=npa/gross,hhi=sum(((p+n)/gross)**2 for s,p,n in exposures),bank_pcr=(23335.24-5706.22)/23335.24)
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',default='output');a=p.parse_args();o=Path(a.output);o.mkdir(parents=True,exist_ok=True);q=summary();(o/'summary.json').write_text(json.dumps(q,indent=2));
    for name,rows in [('synthetic_loans',[dict(id=x['id'],sector=x['sector'],cohort=x['cohort'],balance=x['balance'],**{f'MOB{i}':v for i,v in enumerate(x['mob'])},first_31plus_mob=x['first'],aug_dpd=x['aug'],sep_dpd=x['sep'],aug_grade=x['aug_grade'],sep_grade=x['sep_grade']) for x in q['records']]),('stress',q['stress']),('stress_totals',q['totals'])]:
        with (o/f'{name}.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    print(json.dumps({k:v for k,v in q.items() if k not in ('records','stress')},indent=2))
if __name__=='__main__':main()
