"""Research only: synthetic or historical retail credit labels, never corporate PD."""
import argparse,csv,json,hashlib,pathlib,platform
import numpy as np
import sklearn,shap
from scipy.special import expit,logit
from sklearn.model_selection import train_test_split,StratifiedKFold,GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler,OneHotEncoder,FunctionTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier,GradientBoostingClassifier
from sklearn.metrics import roc_auc_score,roc_curve,average_precision_score,precision_recall_curve,brier_score_loss,log_loss,confusion_matrix
SEED=360
FEATURES=['duration','amount','installment_rate','status','credit_history','savings','employment_duration','number_credits']
GERMAN=['laufzeit','hoehe','rate','laufkont','moral','sparkont','beszeit','bishkred']
SOURCE='https://archive.ics.uci.edu/dataset/573/south+german+credit+update'
def synthetic(n=6000):
 r=np.random.default_rng(SEED); age=r.integers(18,75,n); d=r.integers(6,61,n); a=np.round(r.lognormal(8,.7,n)); i=r.integers(1,5,n); s=r.integers(1,5,n); h=r.integers(0,5,n); v=r.integers(1,6,n); e=r.integers(1,6,n); c=r.integers(1,5,n)
 z=-2.5+.025*(d-24)+.00012*(a-3000)+.35*(i-2)+.65*(s==1)+1.2*(h==0)+.9*(v==1)+.5*(e==1)+.25*(c-1)+1.3*((s==1)&(h==0))+.65*((a/d>250)&(v==1))
 y=r.binomial(1,expit(z)); X=np.column_stack([d,a,i,s,h,v,e,c]).astype(float);X[r.random(X.shape)<.015]=np.nan;return X,y,age

def load_uci(path):
 lines=pathlib.Path(path).read_text(encoding='latin-1').splitlines(); header=lines[0].split(); raw=np.array([[float(x) for x in l.split()] for l in lines[1:] if l.strip()]); label=raw[:,header.index('kredit')]
 if len(header)!=21 or raw.shape!=(1000,21) or set(label)!={0,1} or sum(label==0)!=300: raise ValueError('Unexpected UCI schema/counts')
 return raw[:,[header.index(c) for c in GERMAN]],1-label.astype(int),raw[:,header.index('alter')]
def clean(X):
 X=np.array(X,dtype=float,copy=True);X[~np.isfinite(X)]=np.nan
 for j in (0,1): X[X[:,j]<=0,j]=np.nan
 for j,lo,hi in [(2,1,4),(3,1,4),(4,0,4),(5,1,5),(6,1,5),(7,1,4)]:
  c=X[:,j];X[(c<lo)|(c>hi)|(c!=np.floor(c)),j]=np.nan
 return X
def engineer(X):
 X=clean(X);return np.column_stack([X[:,0],np.log1p(X[:,1]),np.log1p(X[:,1]/X[:,0]),X[:,2:]])
def pipe(m):
 pre=ColumnTransformer([('num',Pipeline([('impute',SimpleImputer(strategy='median',add_indicator=True)),('scale',StandardScaler())]),[0,1,2]),('cat',Pipeline([('impute',SimpleImputer(strategy='constant',fill_value=-99)),('encode',OneHotEncoder(handle_unknown='ignore',sparse_output=False))]),list(range(3,9)))])
 return Pipeline([('features',FunctionTransformer(engineer)),('pre',pre),('model',m)])
def split(y):
 tr,rest=train_test_split(np.arange(len(y)),test_size=.4,stratify=y,random_state=SEED);ca,te=train_test_split(rest,test_size=.5,stratify=y[rest],random_state=SEED+1);return tr,ca,te
def scores(y,p,threshold=.5):
 f,t,_=roc_curve(y,p);auc=roc_auc_score(y,p);tn,fp,fn,tp=map(int,confusion_matrix(y,p>=threshold,labels=[0,1]).ravel())
 return dict(auc=auc,gini=2*auc-1,ks=float(max(t-f)),ap=average_precision_score(y,p),brier=brier_score_loss(y,p),logloss=log_loss(y,p,labels=[0,1]),accuracy=(tn+tp)/len(y),precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None,fpr=fp/(tn+fp) if tn+fp else None,tn=tn,fp=fp,fn=fn,tp=tp,mean_p=float(np.mean(p)),observed=float(np.mean(y)))
def calibrated(m,c):return lambda X:c.predict_proba(logit(np.clip(m.predict_proba(X)[:,1],1e-6,1-1e-6)).reshape(-1,1))[:,1]
def psi(ref,cur):
 edges=np.linspace(0,1,11);a=np.histogram(ref,bins=edges)[0]+.5;b=np.histogram(cur,bins=edges)[0]+.5;a=a/a.sum();b=b/b.sum();return float(np.sum((b-a)*np.log(b/a)))
def write(out,name,rows):
 if rows:
  with open(out/(name+'.csv'),'w',newline='',encoding='utf8') as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def run(mode,source,out):
 out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True);X,y,age=synthetic() if mode=='synthetic' else load_uci(source);X=clean(X);tr,ca,te=split(y);cv=StratifiedKFold(4,shuffle=True,random_state=SEED)
 models=[('Logistic',LogisticRegression(max_iter=1000,random_state=SEED),{'C':[.1,1,10]}),('Decision tree',DecisionTreeClassifier(random_state=SEED),{'max_depth':[3,5,8],'min_samples_leaf':[15,40]}),('Random forest',RandomForestClassifier(n_estimators=80,random_state=SEED,n_jobs=1),{'max_depth':[4,8],'min_samples_leaf':[10,30]}),('Gradient boosting',GradientBoostingClassifier(random_state=SEED),{'n_estimators':[60,120],'max_depth':[2,3],'learning_rate':[.05,.1]})]
 metrics=[];fits={};cvrows=[];curves=[];reliability=[];thresholds=[]
 for name,m,grid in models:
  if 'class_weight' in m.get_params():grid['class_weight']=[None,'balanced']
  gs=GridSearchCV(pipe(m),{'model__'+k:v for k,v in grid.items()},scoring='roc_auc',cv=cv,n_jobs=2,error_score='raise');gs.fit(X[tr],y[tr]);m=gs.best_estimator_
  for par,av,sd in zip(gs.cv_results_['params'],gs.cv_results_['mean_test_score'],gs.cv_results_['std_test_score']):cvrows.append(dict(model=name,parameters=json.dumps(par),cv_auc=float(av),cv_sd=float(sd)))
  rawca=m.predict_proba(X[ca])[:,1];c=LogisticRegression(C=1000,max_iter=1000).fit(logit(np.clip(rawca,1e-6,1-1e-6)).reshape(-1,1),y[ca]);pred=calibrated(m,c);p=pred(X[te]);r=scores(y[te],p);r.update(model=name,cv_auc=float(gs.best_score_),params=json.dumps(gs.best_params_),raw_brier=brier_score_loss(y[te],m.predict_proba(X[te])[:,1]),cal_intercept=float(c.intercept_[0]),cal_slope=float(c.coef_[0,0]));metrics.append(r);fits[name]=(p,pred)
  f,t,_=roc_curve(y[te],p);pr,re,_=precision_recall_curve(y[te],p)
  for typ,xx,yy in [('ROC',f,t),('PR',re,pr)]:
   for j,(a,b) in enumerate(zip(xx,yy)):curves.append(dict(model=name,curve=typ,point=j,x=float(a),y=float(b)))
  for j in range(10):
   lo=j/10;ix=(p>=lo)&(p<(j+1)/10 if j<9 else p<=1);n=int(ix.sum());reliability.append(dict(model=name,lower=lo,n=n,mean_p=float(p[ix].mean()) if n else None,observed=float(y[te][ix].mean()) if n else None))
  for th in [.1,.2,.3,.4,.5,.6,.7,.8,.9]:thresholds.append(dict(model=name,threshold=th,**scores(y[te],p,th)))
  print(name,'done',flush=True)
 champion=max(metrics,key=lambda r:r['cv_auc'])['model'];p,pred=fits[champion];fairness=[]
 for name,mask in [('18-29',age[te]<30),('30-49',(age[te]>=30)&(age[te]<50)),('50+',age[te]>=50)]:
  yy=y[te][mask];pp=p[mask];r=scores(yy,pp);fairness.append(dict(group=name,n=len(yy),bad=int(yy.sum()),flagged=int((pp>=.5).sum()),flag_rate=float((pp>=.5).mean()),**r))
 rng=np.random.default_rng(SEED);imp=[];base=roc_auc_score(y[te],p)
 for j,f in enumerate(FEATURES):
  drops=[]
  for _ in range(5):
   q=X[te].copy();q[:,j]=rng.permutation(q[:,j]);drops.append(base-roc_auc_score(y[te],pred(q)))
  imp.append(dict(feature=f,mean_auc_drop=float(np.mean(drops)),sd=float(np.std(drops))))
 # Exact interventional SHAP in calibrated probability space, 24 development background rows.
 sample=X[te[:20]];ex=shap.Explainer(pred,X[tr[:24]],algorithm='exact',feature_names=FEATURES)(sample);pp=pred(sample);res=np.asarray(ex.base_values)+ex.values.sum(axis=1)-pp
 shp=[dict(feature=f,mean_abs_shap=float(np.abs(ex.values[:,j]).mean())) for j,f in enumerate(FEATURES)];local=[]
 for i,idx in enumerate(te[:20]):local.append(dict(row_id=int(idx),base=float(ex.base_values[i]),prediction=float(pp[i]),residual=float(res[i]),**{f:float(ex.values[i,j]) for j,f in enumerate(FEATURES)}))
 shifted=X[te].copy();shifted[:,0]*=1.35;shifted[:,1]*=1.5;shifted[:,3]=1;ref=pred(X[tr]);drift=[dict(comparison=n,psi=psi(ref,q),mean_score=float(q.mean())) for n,q in [('random holdout',p),('hypothetical shifted inputs',pred(shifted))]]
 eda=[dict(feature=f,missing=int(np.isnan(X[:,j]).sum()),missing_rate=float(np.isnan(X[:,j]).mean()),min=float(np.nanmin(X[:,j])),median=float(np.nanmedian(X[:,j])),max=float(np.nanmax(X[:,j]))) for j,f in enumerate(FEATURES)]
 partitions=[dict(split=n,rows=len(ix),bad=int(y[ix].sum()),good=int(len(ix)-y[ix].sum()),rate=float(y[ix].mean())) for n,ix in [('development',tr),('calibration',ca),('test',te)]]
 predictions=[dict(row_id=int(idx),actual=int(y[idx]),age=int(age[idx]),**{m:float(fits[m][0][i]) for m,_,_ in models}) for i,idx in enumerate(te)]
 checks=[('partition disjoint',not(set(tr)&set(ca) or set(tr)&set(te) or set(ca)&set(te))),('partition total',sum(map(len,[tr,ca,te]))==len(y)),('binary labels',set(y)=={0,1}),('finite bounded predictions',all(np.all(np.isfinite(v[0])&(v[0]>=0)&(v[0]<=1)) for v in fits.values())),('SHAP additive residual',float(np.abs(res).max())<1e-8),('fairness totals',sum(r['n'] for r in fairness)==len(te)),('champion CV selected',champion==max(metrics,key=lambda r:r['cv_auc'])['model']),('age excluded','age' not in FEATURES)]
 for r in metrics:checks.extend([(r['model']+' confusion total',sum(r[k] for k in ['tn','fp','fn','tp'])==len(te)),(r['model']+' Gini',abs(r['gini']-(2*r['auc']-1))<1e-12),(r['model']+' reliability total',sum(x['n'] for x in reliability if x['model']==r['model'])==len(te))])
 for n,rows in [('metrics',metrics),('cv',cvrows),('curves',curves),('calibration',reliability),('thresholds',thresholds),('fairness',fairness),('permutation',imp),('shap_global',shp),('shap_local',local),('drift',drift),('eda',eda),('splits',partitions),('test_predictions',predictions),('checks',[dict(check=n,result='PASS' if b else 'FAIL') for n,b in checks])]:write(out,n,rows)
 summary=dict(mode=mode,source=SOURCE,source_sha256=hashlib.sha256(pathlib.Path(source).read_bytes()).hexdigest() if mode=='uci' else None,seed=SEED,rows=len(y),bad=int(y.sum()),champion=champion,metrics=metrics,checks_passed=sum(b for _,b in checks),checks_total=len(checks),shap_max_residual=float(np.abs(res).max()),versions=dict(python=platform.python_version(),sklearn=sklearn.__version__,numpy=np.__version__,shap=shap.__version__))
 (out/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False));print(json.dumps(summary,indent=2));assert all(b for _,b in checks);return summary
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=['synthetic','uci'],default='synthetic');p.add_argument('--input');p.add_argument('--output',default='output');a=p.parse_args();run(a.mode,a.input,a.output)
