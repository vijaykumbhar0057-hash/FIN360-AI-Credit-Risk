"""FIN360 local genuine UCI research integration. Run in the Module 2 project root."""
import argparse, csv, hashlib, json, math, shutil, sqlite3, sys, tempfile
from contextlib import closing
from pathlib import Path

MODELS=('Logistic','Decision tree','Random forest','Gradient boosting')
SPECS={3:('UCI 350 | Taiwan credit card','https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients','Next-month default payment',30000,6636,30,'default of credit card clients.xls','source_hash'),8:('UCI 573 | South German Credit','https://archive.ics.uci.edu/dataset/573/south+german+credit+update','Historical bad-credit label; oversampled; not a 12-month PD',1000,300,20,'SouthGermanCredit.asc','source_sha256')}

def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    require(bool(rows),f'Empty CSV: {p}'); return rows
def number(v):
    n=float(v); require(math.isfinite(n),'Non-finite number'); return n
def near(a,b): return math.isclose(number(a),number(b),rel_tol=1e-8,abs_tol=1e-10)
def auc_brier(pairs):
    pairs=sorted(pairs,key=lambda x:x[1]); n=len(pairs); pos=sum(y for y,p in pairs); neg=n-pos
    require(pos>0 and neg>0,'Both outcomes required'); require(all(y in (0,1) and 0<=p<=1 for y,p in pairs),'Invalid labels/probabilities')
    i=0; wins=0.; seen_neg=0
    while i<n:
        j=i+1
        while j<n and pairs[j][1]==pairs[i][1]: j+=1
        a=sum(y for y,p in pairs[i:j]); b=j-i-a; wins+=a*(seen_neg+b/2); seen_neg+=b; i=j
    return wins/(pos*neg),sum((p-y)**2 for y,p in pairs)/n

def validate(stage,folder,source,*,fixture=False):
    name,url,outcome,n,events,check_count,filename,hkey=SPECS[stage]
    summary=json.loads((folder/'summary.json').read_text(encoding='utf-8'))
    nkey,ekey=('n','events') if stage==3 else ('rows','bad')
    if fixture: # internal test only; never used by command line integration
        require(summary['mode']=='synthetic','Fixture must be synthetic'); n,events=summary[nkey],summary[ekey]
    else:
        require(summary['mode']=='uci',f'Stage {stage}: not a genuine UCI run')
        require(source.is_file(),f'Missing source: {source}')
        require(summary[hkey]==sha(source),f'Stage {stage}: source SHA256 mismatch')
    require((summary[nkey],summary[ekey])==(n,events),f'Stage {stage}: unexpected record count')
    checks=read(folder/'checks.csv'); status='status' if stage==3 else 'result'
    require(len(checks)==check_count and len({r['check'] for r in checks})==check_count and all(r[status]=='PASS' for r in checks),f'Stage {stage}: validation checks failed or missing')
    if stage==3: require(summary['checks']==check_count and summary['corporate_pd']=='NOT ESTIMATED','Stage 3 summary checks/scope mismatch')
    else: require(summary['checks_passed']==summary['checks_total']==check_count,'Stage 8 summary checks mismatch')
    splits=read(folder/'splits.csv'); ns,es=('n','events') if stage==3 else ('rows','bad')
    require({r['split'] for r in splits}=={'development','calibration','test'} and len(splits)==3,'Invalid splits')
    require(sum(int(r[ns]) for r in splits)==n and sum(int(r[es]) for r in splits)==events,'Split totals differ')
    require(all(int(r[ns])==int(n*({'development':.6,'calibration':.2,'test':.2}[r['split']])) and 0<=int(r[es])<=int(r[ns]) for r in splits),'Split sizes invalid')
    test=next(r for r in splits if r['split']=='test'); pred=read(folder/'test_predictions.csv'); idcol,ycol=('id','target') if stage==3 else ('row_id','actual')
    require(len(pred)==int(test[ns]) and len({r[idcol] for r in pred})==len(pred) and sum(int(r[ycol]) for r in pred)==int(test[es]),'Prediction count, IDs or outcomes differ')
    metrics=read(folder/'metrics.csv'); held=[r for r in metrics if r['split']=='test'] if stage==3 else metrics
    expected=('raw','calibrated') if stage==3 else MODELS
    require(len(held)==len(expected) and {r['model'] for r in held}==set(expected),'Unexpected model list')
    model_rows=[]; prediction_rows=[]; label=f'uci{350 if stage==3 else 573}'
    for r in held:
        m=r['model']; pcol={'raw':'raw_pd','calibrated':'calibrated_pd'}[m] if stage==3 else m
        pairs=[(int(p[ycol]),number(p[pcol])) for p in pred]; a,b=auc_brier(pairs)
        require(near(a,r['auc']) and near(b,r['brier']) and near(2*a-1,r['gini']),f'{name}: {m}: held-out metrics do not reconcile')
        mean=sum(p for y,p in pairs)/len(pairs); observed=sum(y for y,p in pairs)/len(pairs)
        require(near(mean,r['mean_pd' if stage==3 else 'mean_p']) and near(observed,r['actual_rate' if stage==3 else 'observed']),'Mean probability/outcome mismatch')
        if stage==8:
            tn=sum(y==0 and p<.5 for y,p in pairs); fp=sum(y==0 and p>=.5 for y,p in pairs); fn=sum(y==1 and p<.5 for y,p in pairs); tp=sum(y==1 and p>=.5 for y,p in pairs)
            require([tn,fp,fn,tp]==[int(r[k]) for k in ('tn','fp','fn','tp')],f'{m}: confusion matrix mismatch')
        model_rows.append(dict(dataset_id=label,model=m,test_n=len(pairs),test_events=sum(y for y,p in pairs),auc=a,gini=2*a-1,ks=number(r['ks']),brier=b,mean_probability=mean,observed_rate=observed,cv_auc=None if stage==3 else number(r['cv_auc']),selected=int(m==('calibrated' if stage==3 else summary['champion']))))
        prediction_rows.extend(dict(dataset_id=label,model=m,observation=i,actual=y,probability=p) for i,(y,p) in enumerate(pairs,1))
    if stage==8:
        require(summary['champion']==max(model_rows,key=lambda r:r['cv_auc'])['model'],'Champion not selected on development CV')
        local=read(folder/'shap_local.csv'); globals_=read(folder/'shap_global.csv'); features=[r['feature'] for r in globals_]; lookup={r[idcol]:r for r in pred}
        require(len(local)==20 and len({r['row_id'] for r in local})==20,'Unexpected SHAP sample count')
        for r in local:
            require(r['row_id'] in lookup and near(r['prediction'],lookup[r['row_id']][summary['champion']]),'SHAP prediction mismatch')
            require(abs(number(r['base'])+sum(number(r[f]) for f in features)-number(r['prediction']))<1e-8,'SHAP additivity failed')
        for g in globals_: require(near(g['mean_abs_shap'],sum(abs(number(r[g['feature']])) for r in local)/len(local)),'Global SHAP mismatch')
    dataset=dict(dataset_id=label,dataset=name,source_url=url,outcome=outcome,source_sha256=(summary[hkey] if not fixture else 'SYNTHETIC FIXTURE ONLY'),rows=n,events=events,development_n=int(n*.6),calibration_n=int(n*.2),test_n=int(n*.2),source_checks=check_count,selected_model='calibrated' if stage==3 else summary['champion'],scope='GENUINE_HISTORICAL_RETAIL' if not fixture else 'SYNTHETIC_TEST_FIXTURE',corporate_pd='NOT ESTIMATED')
    checks=[dict(dataset_id=label,check=r['check'],status='PASS') for r in checks]
    for r in model_rows: checks.append(dict(dataset_id=label,check=r['model']+' independent held-out AUC/Brier/Gini/means'+(' and confusion matrix' if stage==8 else ''),status='PASS'))
    checks.append(dict(dataset_id=label,check='Dataset counts, split totals and '+('source hash' if not fixture else 'fixture mode'),status='PASS'))
    if stage==8: checks.append(dict(dataset_id=label,check='Champion CV selection and SHAP reconciliation',status='PASS'))
    return dataset,model_rows,prediction_rows,checks

SCHEMA='''
CREATE TABLE research_dataset(dataset_id TEXT PRIMARY KEY,dataset TEXT NOT NULL,source_url TEXT NOT NULL,outcome TEXT NOT NULL,source_sha256 TEXT NOT NULL,rows INTEGER NOT NULL,events INTEGER NOT NULL,development_n INTEGER,calibration_n INTEGER,test_n INTEGER,source_checks INTEGER,selected_model TEXT,scope TEXT,corporate_pd TEXT);
CREATE TABLE research_model(dataset_id TEXT REFERENCES research_dataset,model TEXT,test_n INTEGER,test_events INTEGER,auc REAL,gini REAL,ks REAL,brier REAL,mean_probability REAL,observed_rate REAL,cv_auc REAL,selected INTEGER,PRIMARY KEY(dataset_id,model));
CREATE TABLE research_prediction(dataset_id TEXT,model TEXT,observation INTEGER,actual INTEGER CHECK(actual IN(0,1)),probability REAL CHECK(probability BETWEEN 0 AND 1),PRIMARY KEY(dataset_id,model,observation),FOREIGN KEY(dataset_id,model) REFERENCES research_model);
CREATE TABLE research_check(dataset_id TEXT REFERENCES research_dataset,"check" TEXT,status TEXT,PRIMARY KEY(dataset_id,"check"));
'''

def insert(db,table,rows):
    keys=list(rows[0]); sql=f'INSERT INTO {table} ('+','.join('"'+k+'"' for k in keys)+') VALUES ('+','.join('?' for _ in keys)+')';db.executemany(sql,([r[k] for k in keys] for r in rows))
def export(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def extra(folder,file,dataset):
    # Aggregate only, no raw credit records/IDs exported to BI.
    return [dict(dataset_id=dataset,**r) for r in read(folder/(file+'.csv'))]
def build(root,out,results):
    base=root/'output'/'fin360.sqlite'; require(base.is_file(),f'Missing baseline {base}'); require(not out.exists(),f'Output already exists: {out}. Use a new --output name.')
    out.parent.mkdir(parents=True,exist_ok=True)
    tmp=Path(tempfile.mkdtemp(prefix='uci_build_',dir=out.parent)); tables={k:[] for k in ('research_dataset','research_model','research_prediction','research_check')}
    try:
        for result in results:
            for key,rows in zip(tables,result):tables[key].extend([rows] if key=='research_dataset' else rows)
        bi=tmp/'powerbi';bi.mkdir(); excel=tmp/'excel';excel.mkdir()
        with closing(sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(tmp/'fin360_uci.sqlite')) as db:
            src.backup(db);db.execute('PRAGMA foreign_keys=ON');db.executescript(SCHEMA)
            with db:
                for k,rows in tables.items():insert(db,k,rows)
                for stage,files in [(3,('calibration','thresholds','psi','woe')),(8,('calibration','thresholds','fairness','drift','permutation','shap_global'))]:
                    folder=root/'legacy'/f'stage{stage}'/'output_uci'; ds='uci350' if stage==3 else 'uci573'
                    for file in files:
                        rows=extra(folder,file,ds); table=f'research_s{stage}_{file}';keys=list(rows[0]); db.execute('CREATE TABLE '+table+' ('+','.join('"'+k+'" '+('TEXT' if k in {'dataset_id','model','feature','group','comparison','band'} else 'REAL') for k in keys)+', FOREIGN KEY(dataset_id) REFERENCES research_dataset)')
                        insert(db,table,[{k:(None if v=='' else v) for k,v in r.items()} for r in rows]);export(bi/(table+'.csv'),rows)
            require(db.execute('PRAGMA integrity_check').fetchone()[0]=='ok','DB integrity error');require(not db.execute('PRAGMA foreign_key_check').fetchall(),'DB FK error')
            require(db.execute('SELECT COUNT(*) FROM research_prediction').fetchone()[0]==sum(len(r[2]) for r in results),'Prediction insertion mismatch')
        for k,rows in tables.items():
            if k!='research_prediction':export(bi/(k+'.csv'),rows);export(excel/(k+'.csv'),rows)
        export(excel/'research_s8_shap_global.csv',extra(root/'legacy/stage8/output_uci','shap_global','uci573'))
        (tmp/'manifest.json').write_text(json.dumps({'scope':tables['research_dataset'],'models':tables['research_model'],'passed':len(tables['research_check']),'predictions':len(tables['research_prediction']),'baseline_database_sha256':sha(base)},indent=2,allow_nan=False),encoding='utf-8')
        # Verify source app shape before constructing a separate launcher file.
        app=(root/'streamlit_app.py').read_text(encoding='utf-8');anchor="page=st.sidebar.radio('Workspace',PAGES)";branch=" elif page=='Audit & validation':"
        require(app.count(anchor)==app.count(branch)==1,'Unexpected Streamlit source version; original unchanged')
        app=app.replace(anchor,"PAGES.append('Genuine UCI research')\n"+anchor).replace(branch," elif page=='Genuine UCI research':\n  from integrate_uci import render_research\n  render_research(st, ROOT / "+repr(out.name)+" / 'fin360_uci.sqlite')\n"+branch)
        app=app.replace('Genuine UCI training pending.','See Genuine UCI research for separately validated historical runs.')
        compile(app,'streamlit_app_uci.py','exec')
        app_path=root/'streamlit_app_uci.py';require(not app_path.exists(),'streamlit_app_uci.py exists; rename it before rebuilding')
        tmp.rename(out);app_path.write_text(app,encoding='utf-8')
        print(f'PASS: {len(tables["research_check"])} source and integration checks; {len(tables["research_prediction"])} held-out score rows.');print('Created:',out);print('Created:',app_path)
    finally:
        if tmp.exists():shutil.rmtree(tmp)

def render_research(st,path):
    import pandas as pd
    if not path.is_file():st.error('Run integrate_uci.py first.');return
    st.header('Genuine historical UCI credit research')
    st.warning('Research only. Distinct historical retail populations and outcomes. No corporate PD, underwriting or loan approval. South German bad-credit labels are oversampled.')
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        def q(sql,params=()):return pd.read_sql_query(sql,db,params=params)
        ds=q('SELECT * FROM research_dataset');st.dataframe(ds,hide_index=True);d=st.selectbox('Historical dataset',ds.dataset_id.tolist());r=q('SELECT * FROM research_model WHERE dataset_id=?',(d,));st.dataframe(r,hide_index=True);st.bar_chart(r.set_index('model')[['auc','brier']]);m=st.selectbox('Model variant',r.model.tolist());cut=st.slider('Research classification threshold',0.,1.,.5);p=q('SELECT actual,probability FROM research_prediction WHERE dataset_id=? AND model=?',(d,m));flag=p.probability>=cut;st.write({'TP':int(((p.actual==1)&flag).sum()),'FP':int(((p.actual==0)&flag).sum()),'TN':int(((p.actual==0)&~flag).sum()),'FN':int(((p.actual==1)&~flag).sum())});stage=3 if d=='uci350' else 8;cal=q(f'SELECT * FROM research_s{stage}_calibration');
        if stage==8:cal=cal[cal.model==m];st.bar_chart(q('SELECT feature,mean_abs_shap FROM research_s8_shap_global').set_index('feature'));st.caption('SHAP: selected development champion only; sample-based probability contributions.');st.dataframe(q('SELECT * FROM research_s8_fairness'));st.dataframe(q('SELECT * FROM research_s8_drift'))
        else:st.caption('Calibration bins refer to the calibrated model only.');st.dataframe(q('SELECT * FROM research_s3_woe'))
        st.subheader('Calibration bins');st.dataframe(cal,hide_index=True);st.subheader('Validation');st.dataframe(q('SELECT * FROM research_check WHERE dataset_id=?',(d,)),hide_index=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',default='uci_integrated');args=p.parse_args();root=Path(__file__).resolve().parent;require(Path(args.output).name==args.output and args.output not in ('.','..'),'Use a new folder name only');results=[]
    for stage,sp in SPECS.items():
        folder=root/'legacy'/f'stage{stage}';results.append(validate(stage,folder/'output_uci',folder/'data'/sp[6]))
    build(root,root/args.output,results)
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,sqlite3.Error) as e:print('INTEGRATION STOPPED:',e,file=sys.stderr);sys.exit(1)
