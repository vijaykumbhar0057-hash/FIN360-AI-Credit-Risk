"""FIN360 Stage 3. Retail next-month default modelling; never corporate PD.
Real mode requires the original UCI dataset locally; synthetic mode is a software test.
"""
import argparse,csv,json,hashlib,math,sys
from pathlib import Path
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score,roc_curve,brier_score_loss,log_loss,confusion_matrix,average_precision_score
ROOT=Path(__file__).resolve().parent
SEED=3602026; ALPHA=.5
# Bins fixed before fitting; intervals [left,right), and MISSING. No test-derived edges.
SPECS={'recent_status':[-1,0,1,2,3], 'earlier_delays':[1,2,4], 'utilization':[0,.25,.5,.75,1], 'payment_ratio':[0,.05,.2,.5,1], 'credit_limit':[50000,100000,200000,350000]}
NAMES=list(SPECS)

def write_csv(path,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def read_uci(path):
    """Accept original XLS or CSV (original names or UCI X1..X23/Y). No inferred labels."""
    if path.suffix.lower()=='.xls':
        import xlrd
        s=xlrd.open_workbook(str(path)).sheet_by_index(0); records=[s.row_values(i) for i in range(s.nrows)]
    else:
        with path.open(encoding='utf-8-sig',newline='') as f: records=list(csv.reader(f))
    def norm(x):return str(x).strip().lower().replace('.','_').replace(' ','_')
    header=None
    for i,row in enumerate(records[:5]):
        h=[norm(x) for x in row]
        if 'id' in h and ('limit_bal' in h or 'x1' in h):header=h;start=i+1;break
    if header is None:raise ValueError('UCI header not found')
    aliases={'id':['id'],'limit':['limit_bal','x1'],'recent':['pay_0','pay_1','x6'],'bill':['bill_amt1','x12'],'prior_bill':['bill_amt2','x13'],'payment':['pay_amt1','x18'],'target':['default_payment_next_month','default','y']}
    for i in range(2,7):aliases[f'pay{i}']=[f'pay_{i}',f'x{i+5}']
    def index(k):return next((header.index(a) for a in aliases[k] if a in header),None)
    inds={k:index(k) for k in aliases}
    if any(v is None for v in inds.values()):raise ValueError(f'Missing required fields: {inds}')
    def number(x):
        try:return float(x)
        except (ValueError,TypeError):return float('nan')
    rows=[]
    for row in records[start:]:
        if not row or not any(str(v).strip() for v in row):continue
        if len(row)!=len(header):raise ValueError('Malformed row')
        rows.append([number(row[inds[k]]) for k in aliases])
    a=np.array(rows,float); names=list(aliases);d={k:a[:,i] for i,k in enumerate(names)}
    if len(a)!=30000 or np.sum(d['target']==1)!=6636 or not np.isin(d['target'],[0,1]).all():raise ValueError('Not the expected full UCI dataset (30,000 clients, 6,636 events)')
    if not np.isfinite(d['id']).all() or len(np.unique(d['id']))!=len(a):raise ValueError('Missing/duplicate IDs')
    return d,hashlib.sha256(path.read_bytes()).hexdigest()

def synthetic(n=12000):
    """Completely simulated records; not sampled or reconstructed from UCI."""
    r=np.random.default_rng(SEED);limit=np.clip(np.exp(r.normal(11.7,.85,n)),10000,900000).round();recent=r.choice([-2,-1,0,1,2,3,4],n,p=[.1,.17,.40,.12,.12,.06,.03]); earlier=np.clip(r.poisson(.55+np.maximum(recent,0)*.65),0,5);util=np.clip(r.beta(1.8,2,n)+.07*np.maximum(recent,0),-.2,2);prior=limit*r.uniform(.1,.9,n);ratio=np.clip(r.beta(1.1,3.6,n)/(1+.35*np.maximum(recent,0)),0,2);bill=limit*util;payment=prior*ratio
    z=-2.3+.63*np.maximum(recent,0)+.28*earlier+.9*util-1.5*ratio-.25*np.log(limit/100000);y=r.binomial(1,1/(1+np.exp(-z)))
    d=dict(id=np.arange(1,n+1),limit=limit,recent=recent.astype(float),bill=bill,prior_bill=prior,payment=payment,target=y)
    for i in range(2,7):d[f'pay{i}']=(earlier>=i-1).astype(float)
    # Deliberate missing fields exercise missing bucket. Target and ID untouched.
    d['recent'][r.choice(n,100,replace=False)]=np.nan;d['prior_bill'][r.choice(n,120,replace=False)]=0
    return d,'synthetic RNG seed 3602026 (not UCI)'

def features(d):
    recent=np.asarray(d['recent'],float).copy();recent[~np.isin(recent,np.arange(-2,10))]=np.nan
    earlier=np.stack([d[f'pay{i}'] for i in range(2,7)],axis=1);valid=np.isin(earlier,np.arange(-2,10)).all(axis=1);count=np.where(valid,(earlier>=1).sum(axis=1),np.nan)
    limit=np.asarray(d['limit'],float);limit=np.where(np.isfinite(limit)&(limit>0),limit,np.nan)
    def ratio(a,b):
        with np.errstate(divide='ignore',invalid='ignore'):return np.where(np.isfinite(a)&np.isfinite(b)&(b>0),a/b,np.nan)
    # Negative bills can be credit balances; retain in separate <0 utilization bin.
    pay=np.where(d['payment']>=0,d['payment'],np.nan)
    return dict(recent_status=recent,earlier_delays=count,utilization=ratio(d['bill'],limit),payment_ratio=ratio(pay,d['prior_bill']),credit_limit=limit)

def bin_values(x,edges):return np.where(np.isfinite(x),np.searchsorted(edges,x,side='right'),len(edges)+1).astype(int)
def label(edges,i):
    if i==len(edges)+1:return 'MISSING'
    return f'[{"-inf" if i==0 else edges[i-1]}, {"inf" if i==len(edges) else edges[i]})'

def fit_woe(bins,y,train):
    maps={};rows=[]
    for name,b in bins.items():
        k=len(SPECS[name])+2;tot_good=int((y[train]==0).sum());tot_bad=int((y[train]==1).sum());maps[name]=[]
        for i in range(k):
            m=b[train]==i;g=int(((y[train]==0)&m).sum());bad=int(((y[train]==1)&m).sum());dg=(g+ALPHA)/(tot_good+k*ALPHA);db=(bad+ALPHA)/(tot_bad+k*ALPHA);woe=float(np.log(dg/db));iv=(dg-db)*woe
            # Unseen training bins get neutral WoE (no data); IV still calculated from smoothing.
            used=woe if g+bad else 0.
            maps[name].append(used);rows.append(dict(feature=name,bin_id=i,band=label(SPECS[name],i),good=g,bad=bad,total_good=tot_good,total_bad=tot_bad,k=k,alpha=ALPHA,dist_good=dg,dist_bad=db,woe=woe,iv=iv,woe_used=used))
    return maps,rows

def sigmoid(x):return 1/(1+np.exp(-np.clip(x,-700,700)))
def metrics(y,p):
    fpr,tpr,_=roc_curve(y,p);auc=roc_auc_score(y,p);return dict(n=len(y),events=int(y.sum()),actual_rate=float(y.mean()),mean_pd=float(p.mean()),auc=float(auc),gini=float(2*auc-1),ks=float(np.max(tpr-fpr)),brier=float(brier_score_loss(y,p)),log_loss=float(log_loss(y,p)),average_precision=float(average_precision_score(y,p)))

def run(mode,path,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);d,sha=synthetic() if mode=='synthetic' else read_uci(Path(path));y=d['target'].astype(int);idx=np.arange(len(y));train,hold=train_test_split(idx,test_size=.4,random_state=SEED,stratify=y);cal,test=train_test_split(hold,test_size=.5,random_state=SEED+1,stratify=y[hold]);f=features(d);bins={n:bin_values(f[n],SPECS[n]) for n in NAMES};maps,woe=fit_woe(bins,y,train);X=np.column_stack([np.array(maps[n])[bins[n]] for n in NAMES]);model=LogisticRegression(C=1,solver='lbfgs',max_iter=2000).fit(X[train],y[train]);z=model.decision_function(X);p=sigmoid(z);platt=LogisticRegression(C=1e6,solver='lbfgs',max_iter=2000).fit(z[cal,None],y[cal]);a=float(platt.intercept_[0]);b=float(platt.coef_[0,0]);q=sigmoid(a+b*z)
    if b<=0:raise RuntimeError('Calibration slope nonpositive; reject model')
    split=[dict(split=s,n=len(i),events=int(y[i].sum()),non_events=int(len(i)-y[i].sum()),event_rate=float(y[i].mean())) for s,i in [('development',train),('calibration',cal),('test',test)]]
    met=[]
    for s,i in [('development',train),('calibration',cal),('test',test)]:
        for kind,pr in [('raw',p),('calibrated',q)]:met.append(dict(split=s,model=kind,**metrics(y[i],pr[i])))
    eda=[];psi=[]
    for name in NAMES:
        arr=f[name];finite=arr[np.isfinite(arr)];eda.append(dict(feature=name,missing=int(np.sum(~np.isfinite(arr))),minimum=float(np.min(finite)),median=float(np.median(finite)),maximum=float(np.max(finite))))
        k=len(SPECS[name])+2;d1=(np.bincount(bins[name][train],minlength=k)+ALPHA)/(len(train)+k*ALPHA);d2=(np.bincount(bins[name][test],minlength=k)+ALPHA)/(len(test)+k*ALPHA);psi.append(dict(feature=name,psi=float(np.sum((d2-d1)*np.log(d2/d1)))))
    reliability=[]
    for lo in range(10):
        m=(q[test]>=lo/10)&(q[test]<(lo+1)/10 if lo<9 else q[test]<=1);ii=test[m];reliability.append(dict(lower=lo/10,upper=(lo+1)/10,n=len(ii),events=int(y[ii].sum()),sum_pd=float(q[ii].sum()),observed_rate=float(y[ii].mean()) if len(ii) else '',mean_pd=float(q[ii].mean()) if len(ii) else ''))
    threshold=[]
    for t in [.1,.2,.3,.4,.5,.6,.7,.8,.9]:
        tn,fp,fn,tp=confusion_matrix(y[test],q[test]>=t,labels=[0,1]).ravel();threshold.append(dict(threshold=t,tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp),recall=tp/(tp+fn),precision=tp/(tp+fp) if tp+fp else '',fpr=fp/(fp+tn)))
    fpr,tpr,th=roc_curve(y[test],q[test]);roc=[dict(fpr=float(x),tpr=float(yy),threshold=float(tt) if np.isfinite(tt) else '') for x,yy,tt in zip(fpr,tpr,th)]
    # Fixed sample chosen by row index, no optimization against test outcomes.
    ix=int(test[0]);sample=[dict(feature=n,value=float(f[n][ix]) if np.isfinite(f[n][ix]) else '',band=label(SPECS[n],bins[n][ix]),woe=float(X[ix,j]),coefficient=float(model.coef_[0,j]),contribution=float(X[ix,j]*model.coef_[0,j])) for j,n in enumerate(NAMES)]
    checks=[]
    def ck(name,ok):checks.append(dict(check=name,status='PASS' if ok else 'FAIL'));assert ok,name
    ck('Split complete',len(np.unique(np.r_[train,cal,test]))==len(y));ck('Development/calibration disjoint',not np.intersect1d(train,cal).size);ck('Test isolated',not np.intersect1d(test,np.r_[train,cal]).size);ck('Binary labels',np.isin(y,[0,1]).all());ck('ID unique',len(np.unique(d['id']))==len(y));ck('Finite transformed values',np.isfinite(X).all());ck('Raw probabilities bounded',((p>=0)&(p<=1)).all());ck('Calibrated probabilities bounded',((q>=0)&(q<=1)).all());ck('Logit reproduction',np.max(np.abs(p-model.predict_proba(X)[:,1]))<1e-10);ck('Calibration reproduction',np.max(np.abs(q-platt.predict_proba(z[:,None])[:,1]))<1e-10);ck('Calibration ranking preserved',abs(roc_auc_score(y[test],p[test])-roc_auc_score(y[test],q[test]))<1e-10);ck('Reliability counts reconcile',sum(r['n'] for r in reliability)==len(test));ck('Reliability events reconcile',sum(r['events'] for r in reliability)==int(y[test].sum()));ck('Threshold counts reconcile',all(sum(r[k] for k in ['tn','fp','fn','tp'])==len(test) for r in threshold));ck('Explanation reproduces logit',abs(sum(r['contribution'] for r in sample)+model.intercept_[0]-z[ix])<1e-10)
    for n in NAMES:
        r=[v for v in woe if v['feature']==n];ck(n+' training counts',sum(v['good']+v['bad'] for v in r)==len(train));ck(n+' distributions',abs(sum(v['dist_good'] for v in r)-1)<1e-10 and abs(sum(v['dist_bad'] for v in r)-1)<1e-10);ck(n+' nonnegative IV',all(v['iv']>=-1e-12 for v in r))
    summary=dict(mode=mode,source_hash=sha,source='UCI DOI 10.24432/C55S3H' if mode=='uci' else 'simulated software-test fixture',n=len(y),events=int(y.sum()),seed=SEED,intercept=float(model.intercept_[0]),calibration_intercept=a,calibration_slope=b,sample_id=int(d['id'][ix]),sample_y=int(y[ix]),sample_raw=float(p[ix]),sample_calibrated=float(q[ix]),checks=len(checks),oot='UNAVAILABLE: single outcome cohort; random holdout is not time validation',corporate_pd='NOT ESTIMATED',sklearn_version=__import__('sklearn').__version__)
    for name,rows in [('splits',split),('metrics',met),('woe',woe),('eda',eda),('psi',psi),('calibration',reliability),('thresholds',threshold),('roc',roc),('explanation',sample),('checks',checks),('test_predictions',[dict(id=int(d['id'][i]),target=int(y[i]),raw_pd=float(p[i]),calibrated_pd=float(q[i])) for i in test])]:write_csv(out/(name+'.csv'),rows)
    (out/'summary.json').write_text(json.dumps(summary,indent=2));(out/'model.json').write_text(json.dumps(dict(mode=mode,edges=SPECS,woe=maps,intercept=summary['intercept'],coefficients=dict(zip(NAMES,model.coef_[0].tolist())),calibration_intercept=a,calibration_slope=b),indent=2));print(json.dumps(summary,indent=2));print([r for r in met if r['split']=='test']);return summary
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['synthetic','uci'],required=True);p.add_argument('--input');p.add_argument('--output',default=str(ROOT/'output'));a=p.parse_args();
    if a.mode=='uci' and not a.input:p.error('--input is required for real mode')
    run(a.mode,a.input,a.output)
