"""FIN360 Stage 10: reproducible cached-workbook ETL, normalized analytics, separate demo workflow.
All probabilities and loan terms are hypothetical or synthetic. No actual approvals.
"""
from contextlib import closing
import argparse,csv,hashlib,json,math,sqlite3,sys
from pathlib import Path
from xlsx_read import read_book
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'legacy/stage9'))
import lending
SCENARIOS=['Base','Moderate','Severe']
SCOPES={
 'corp_actual':('Automotive Axles','HISTORICAL PUBLIC','Standalone company; LTM to 2026-09-30, retrospective'),
 'corp_diagnostic':('Automotive Axles','ILLUSTRATIVE','Original application, diagnostic only'),
 'corp_snapshot':('Automotive Axles','ILLUSTRATIVE','Later hypothetical exposure after first principal repayment'),
 'bank_capital':('ICICI Bank','HISTORICAL PUBLIC','Regulatory consolidated, 2026-09-30'),
 'bank_quality':('ICICI Bank','HISTORICAL PUBLIC','Standalone customer-assets basis, historical'),
 'bank_stress':('ICICI Bank','ILLUSTRATIVE','Static bank-wide capital stress, not forecast'),
 'pd_lab':('Retail PD laboratory','SYNTHETIC','Stage 3 synthetic next-month outcome fixture'),
 'ml_lab':('Retail ML laboratory','SYNTHETIC','Stage 8 synthetic credit outcome fixture'),
 'portfolio':('Fictional portfolio','SYNTHETIC','Stage 7 loan-level simulated portfolio'),
 'workflow':('Demo lending applications','SYNTHETIC / ILLUSTRATIVE','Fictional onboarding and review; no actual decision')}
# metric key, sheet, cell, unit, scope. Source URL or lineage is attached to every row.
MAP=[('revenue','Credit Dashboard','B8','INR crore','corp_actual'),('ebitda','Credit Dashboard','B9','INR crore','corp_actual'),('ebitda_margin','Credit Dashboard','B10','fraction','corp_actual'),('current_ratio','Credit Dashboard','B11','multiple','corp_actual'),('external_rating','Credit Dashboard','B6','text','corp_actual'),('diagnostic_score','S2 Dashboard','B9','points','corp_diagnostic'),('evidence_coverage','S2 Dashboard','B6','fraction','corp_diagnostic'),('grade','S2 Dashboard','B10','text','corp_diagnostic'),('formal_grade','S2 Dashboard','B11','text','corp_diagnostic'),('request','S9 Dashboard','B5','INR crore','corp_diagnostic'),('moderate_dscr','S9 Dashboard','B6','multiple','corp_diagnostic'),('loan_ceiling','S9 Dashboard','B8','INR crore','corp_diagnostic'),('funding_gap','S9 Dashboard','B9','INR crore','corp_diagnostic'),('collateral_proxy','S9 Dashboard','B10','INR crore','corp_diagnostic'),('route','S9 Dashboard','B14','text','corp_diagnostic'),('actual_pd','S9 Snapshot','B17','text','corp_snapshot'),('actual_dpd','S9 Snapshot','B23','text','corp_snapshot'),('drawn','S9 Snapshot','B5','INR crore','corp_snapshot'),('undrawn','S9 Snapshot','B6','INR crore','corp_snapshot'),('rwa','S9 Snapshot','B9','INR crore','corp_snapshot'),('capital','S9 Snapshot','B11','INR crore','corp_snapshot'),('ecl12','S9 Snapshot','B12','INR crore','corp_snapshot'),('ecl_life','S9 Snapshot','B13','INR crore','corp_snapshot'),('ecl_default','S5 Dashboard','E10','INR crore','corp_snapshot'),('raroc','S9 Snapshot','B15','fraction','corp_snapshot'),('required_rate','S9 Snapshot','B16','fraction','corp_snapshot'),('pd_auc','S3 Dashboard','B10','fraction','pd_lab'),('pd_gini','S3 Dashboard','B11','fraction','pd_lab'),('pd_ks','S3 Dashboard','B12','fraction','pd_lab'),('pd_brier','S3 Dashboard','B14','number','pd_lab'),('bank_cet1','S6 Bank Capital','B7','INR crore','bank_capital'),('bank_at1','S6 Bank Capital','B8','INR crore','bank_capital'),('bank_tier2','S6 Bank Capital','B14','INR crore','bank_capital'),('bank_capital','S6 Bank Capital','B15','INR crore','bank_capital'),('bank_rwa','S6 Bank Capital','B19','INR crore','bank_capital'),('bank_crar','S6 Bank Capital','B24','fraction','bank_capital'),('bank_cet1_reported','S6 Bank Capital','B23','fraction','bank_capital'),('bank_cet1_computed','S6 Bank Capital','B20','fraction','bank_capital'),('bank_gnpa','S7 Bank Quality','D8','fraction','bank_quality'),('bank_nnpa','S7 Bank Quality','D9','fraction','bank_quality'),('bank_pcr','S7 Bank Quality','D10','fraction','bank_quality'),('bank_pcr_proxy','S7 Bank Quality','D11','fraction','bank_quality')]
MAP += [('bank_credit_rwa','S6 Bank Capital','B16','INR crore','bank_capital'),('bank_market_rwa','S6 Bank Capital','B17','INR crore','bank_capital'),('bank_operational_rwa','S6 Bank Capital','B18','INR crore','bank_capital')]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def connect(path):
 db=sqlite3.connect(path);db.execute('PRAGMA foreign_keys=ON');return db

def build(workbook, out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True); path=out/'fin360.sqlite'
 if path.exists():raise FileExistsError('Use a new output directory; never overwrite review data')
 b=read_book(workbook)
 def v(s,c):
  x=b[s][c];val=x['value']
  if x['type']=='e' or val is None:raise ValueError(f'Missing/error cache {s}!{c}; recalculate in Excel and save')
  return val
 def optional(s,c):return b[s].get(c,{}).get('value')
 def url(s,c):
  row=''.join(x for x in c if x.isdigit());
  if s=='S6 Bank Capital':return v(s,'D'+row)
  if s=='S7 Bank Quality':return v(s,'E'+row)
  if s=='Credit Dashboard':return v('Sources and Roadmap','B6' if c=='B6' else 'B5')
  return f'Stage 9 master: {s}!{c}'
 db=connect(path);db.executescript((ROOT/'sql/schema.sql').read_text())
 db.executemany('INSERT INTO scope VALUES(?,?,?,?)',[(k,*x) for k,x in SCOPES.items()]);db.executemany('INSERT INTO scenario VALUES(?)',[(s,) for s in SCENARIOS]);db.execute('INSERT INTO provenance VALUES(?,?,?)',(1,Path(workbook).name,sha(workbook)))
 for key,s,c,u,k in MAP:
  x=v(s,c); db.execute('INSERT INTO metric VALUES(?,?,?,?,?,?,?,?)',(key,k,s,c,u,x if isinstance(x,(int,float)) else None,x if isinstance(x,str) else None,url(s,c)))
 for i,sc in enumerate(SCENARIOS):
  col='BCD'[i]; s='S5 '+sc;weight=v('S5 Dashboard',col+'5')
  db.execute('INSERT INTO scenario_weight VALUES(?,?)',(sc,weight))
  for j,c in enumerate('BCDE',1):
   vals=[v(s,c+str(r)) for r in (6,7,8,9,10,11,12,19,20,24,25,26,27)]
   db.execute('INSERT INTO ecl_annual VALUES('+','.join('?'*15)+')',(sc,j,*vals))
  db.execute('INSERT INTO recovery VALUES(?,?,?,?,?)',(sc,*[v('S4 Dashboard',col+str(r)) for r in (7,9,10,13)]))
  db.execute('INSERT INTO capital_stress VALUES(?,?,?,?,?,?)',(sc,*[v('S6 Stress',col+str(r)) for r in (9,13,17,20,24)]))
  db.execute('INSERT INTO ews VALUES(?,?,?,?,?,?)',(sc,*[v('S7 EWS',col+str(r)) for r in (5,6,8,12,20)]))
 for c,date in zip('BCD',['2025-09-30','2026-06-30','2026-09-30']):
  db.execute('INSERT INTO bank_quality VALUES(?,?,?,?,?,?,?)',(date,*[v('S7 Bank Quality',c+str(r)) for r in (5,6,8,9,10,11)]))
 for r in range(5,9):
  db.execute('INSERT INTO npa_movement VALUES(?,?,?,?,?,?,?,?)',tuple(v('S7 NPA Movement',c+str(r)) for c in 'ABCDFGHI'))
 for r in range(5,125):
  s='S7 Synthetic Loans'; a=lambda c:v(s,c+str(r)); ident=a('A');sector=a('B');db.execute('INSERT OR IGNORE INTO sector VALUES(?)',(sector,));db.execute('INSERT INTO loan VALUES(?,?,?,?,?,?)',(ident,sector,int(a('C')),a('D'),optional(s,'N'+str(r)), 'portfolio'))
  for date,dc,bc in [('2026-08-31','O','Q'),('2026-09-30','P','R')]: db.execute('INSERT INTO loan_observation VALUES(?,?,?,?)',(ident,date,a(dc),a(bc)))
 for r in range(5,9):
  s='S8 Metrics'; vals=[v(s,c+str(r)) for c in 'ABCDEFGHIJKLMNOPQR'];db.execute('INSERT INTO ml_model VALUES('+','.join('?'*18)+')',vals)
 for r in range(5,1205):
  s='S8 Predictions'; ident=int(v(s,'A'+str(r)));db.execute('INSERT INTO ml_observation VALUES(?,?,?)',(ident,int(v(s,'B'+str(r))),optional(s,'C'+str(r))))
  for c,model in zip('DEFG',['Logistic','Decision tree','Random forest','Gradient boosting']):db.execute('INSERT INTO ml_prediction VALUES(?,?,?)',(ident,model,v(s,c+str(r))))
 for r in range(5,25):
  s='S8 SHAP Local';ident=int(v(s,'A'+str(r)));db.execute('INSERT INTO shap_explanation VALUES(?,?,?)',(ident,v(s,'B'+str(r)),v(s,'C'+str(r))))
  for c in 'DEFGHIJK': db.execute('INSERT INTO shap_contribution VALUES(?,?,?)',(ident,v(s,c+'4'),v(s,c+str(r))))
 # Additional frozen monitoring and model diagnostics, all synthetic.
 for r in range(5,9):
  for j,c in enumerate('CDEFGHIJ',1):
   val=optional('S7 Vintage',c+str(r));db.execute('INSERT INTO vintage VALUES(?,?,?,?)',(int(v('S7 Vintage','A'+str(r))),j,int(v('S7 Vintage','B'+str(r))),val))
 for r in range(5,11):
  for c in 'BCDEFG':db.execute('INSERT INTO grade_migration VALUES(?,?,?,?)',(v('S7 Migration','A'+str(r)),v('S7 Migration',c+'4'),int(v('S7 Migration',c+str(r))),v('S7 Migration',c+str(r+8))))
 for r in range(33,36):db.execute('INSERT INTO portfolio_stress VALUES('+','.join('?'*11)+')',tuple(v('S7 Stress',c+str(r)) for c in 'ABCDEFGHIJK'))
 for r in range(5,11):db.execute('INSERT INTO pd_metrics VALUES('+','.join('?'*12)+')',tuple(v('S3 Metrics',c+str(r)) for c in 'ABCDEFGHIJKL'))
 # Read immutable shipped diagnostic CSVs, not new model training.
 for table,relative,cols in [('ml_fairness','stage8/output/fairness.csv',['group','n','bad','flag_rate','recall','fpr']),('ml_drift','stage8/output/drift.csv',['comparison','psi','mean_score']),('ml_importance','stage8/output/permutation.csv',['feature','mean_auc_drop','sd']),('ml_calibration','stage8/output/calibration.csv',['model','lower','n','mean_p','observed'])]:
  f=ROOT/'legacy'/relative
  with f.open(newline='') as h:
   for row in csv.DictReader(h):db.execute('INSERT INTO '+table+' VALUES('+','.join('?'*len(cols))+')',[row[k] if k in ('group','comparison','feature','model') else float(row[k]) if row[k] else None for k in cols])
 # Carry the Stage 9 source baseline faithfully. The workflow engine runs fresh in a separate SQLite database.
 apps=lending.fixtures(); results=[lending.assess(a) for a in apps]
 for a,res in zip(apps,results):
  db.execute('INSERT INTO application VALUES(?,?,?,?,?,?,?,?,?,?,?)',(a.case_id,a.description,a.basis,a.requested,a.project_cost,a.contribution,res['dscr'],res['diagnostic_cap'],res['funding_shortfall'],res['route'],res['actual_decision']))
  db.executemany('INSERT INTO reason VALUES(?,?)',[(a.case_id,x) for x in res['reason_codes']]);db.executemany('INSERT INTO evidence VALUES(?,?,?)',[(a.case_id,k,g) for k,g in zip(lending.GATES,a.gates)])
  for i,cash in enumerate(a.cfads,1): db.execute('INSERT INTO application_cashflow VALUES(?,?,?,?)',(a.case_id,i,cash,a.existing_service+a.revolver_drawn*a.revolver_rate+a.requested*(.2+a.rate*(1-(i-1)/5))))
 db.commit();db.close()
 lending.run(out/'workflow')
 # normalize baseline audit events from freshly generated workflow; live review audit stays in its source DB.
 with closing(connect(path)) as db, db:
  for e in json.loads((out/'workflow/audit.json').read_text()):
   body=e['body'];db.execute('INSERT INTO audit_event VALUES(?,?,?,?,?,?,?,?)',(e['seq'],body['case'],body['actor'],body['action'],body['time'],e['prev'],e['hash'],json.dumps(body['detail'],sort_keys=True)))
 checks=validate(path,workbook,out/'workflow/demo.sqlite');(out/'validation.json').write_text(json.dumps(checks,indent=2));
 if not all(c['pass'] for c in checks):raise RuntimeError('Validation failed; see validation.json')
 export_csv(path,out/'powerbi');print(f'{len(checks)} reconciliation checks passed; {path}')
 return checks

def validate(path, workbook, workflow):
 b=read_book(workbook);checks=[]
 def v(s,c):return b[s][c]['value']
 def ck(name,a,e):checks.append({'check':name,'actual':a,'expected':e,'pass':math.isclose(a,e,rel_tol=1e-9,abs_tol=1e-8) if isinstance(a,(float,int)) and isinstance(e,(float,int)) else a==e})
 with closing(connect(path)) as db, db:
  q=lambda sql,args=():db.execute(sql,args).fetchone()[0]
  ck('DB integrity',q('PRAGMA integrity_check'),'ok');ck('FK violations',len(db.execute('PRAGMA foreign_key_check').fetchall()),0)
  ck('workbook SHA',q('SELECT sha256 FROM provenance'),sha(workbook));ck('scope count',q('SELECT COUNT(*) FROM scope'),len(SCOPES))
  ck('all source metrics',q('SELECT COUNT(*) FROM metric'),len(MAP))
  for k,s,c,u,scope in MAP:ck('source '+k,q('SELECT COALESCE(value_num,value_text) FROM metric WHERE metric_id=?',(k,)),v(s,c))
  ck('weights',q('SELECT SUM(weight) FROM scenario_weight'),1);ck('annual ECL rows',q('SELECT COUNT(*) FROM ecl_annual'),12)
  ck('weighted 12m ECL',q('SELECT SUM(weighted_ecl) FROM v_ecl WHERE year=1'),v('S5 Dashboard','E8'));ck('weighted lifetime ECL',q('SELECT SUM(weighted_ecl) FROM v_ecl'),v('S5 Dashboard','E9'))
  for sc,y,p,s,m,end,cum,t,r,tl,rl,df1,df2,te,re in db.execute('SELECT * FROM ecl_annual'):
   ck(f'{sc} y{y} marginal PD',m,p*s);ck(f'{sc} y{y} survival',end,s-m);ck(f'{sc} y{y} cumulative',cum,1-end);ck(f'{sc} y{y} ECL',te+re,m*(tl*df1+rl*df2))
  ck('synthetic portfolio count',q('SELECT COUNT(*) FROM loan'),120);ck('portfolio balance',q('SELECT SUM(balance) FROM loan'),1209.36);ck('NPA balance',q("SELECT SUM(balance) FROM loan JOIN loan_observation USING(loan_id) WHERE observation_date='2026-09-30' AND bucket='NPA'"),27.74)
  ck('loan observations',q('SELECT COUNT(*) FROM loan_observation'),240);ck('ML observations',q('SELECT COUNT(*) FROM ml_observation'),1200);ck('ML predictions',q('SELECT COUNT(*) FROM ml_prediction'),4800)
  for model,brier in db.execute('SELECT model,cal_brier FROM ml_model'):
   ck(model+' independent Brier',q('SELECT AVG((probability-target)*(probability-target)) FROM ml_prediction JOIN ml_observation USING(row_id) WHERE model=?',(model,)),brier)
  for ident,base,pred in db.execute('SELECT * FROM shap_explanation'):ck(f'SHAP {ident}',base+q('SELECT SUM(contribution) FROM shap_contribution WHERE row_id=?',(ident,)),pred)
  for period,opening,add,rec,wo,sales,calc,reported in db.execute('SELECT * FROM npa_movement'):ck(period+' NPA movement',opening+add-rec-wo-sales,calc)
  ck('migration count',q('SELECT SUM(accounts) FROM grade_migration'),120);ck('portfolio severe NPA',q("SELECT closing_ratio FROM portfolio_stress WHERE scenario='Severe'"),v('S7 Stress','K35'));ck('unseasoned vintage nulls',q('SELECT COUNT(*) FROM vintage WHERE cumulative_rate IS NULL'),15)
  ck('applications',q('SELECT COUNT(*) FROM application'),10);ck('actual decisions',q("SELECT COUNT(*) FROM application WHERE actual_decision!='NONE'"),0);ck('audit events',q('SELECT COUNT(*) FROM audit_event'),22)
  for i,(ident,dscr,cap,gap,route) in enumerate(db.execute('SELECT case_id,dscr,diagnostic_cap,funding_shortfall,route FROM application ORDER BY rowid'),5):
   for field,x,col in [('DSCR',dscr,'C'),('cap',cap,'F'),('gap',gap,'G'),('route',route,'K')]:ck(ident+' '+field,x,v('S9 Decision',col+str(i)))
  ck('recomputed bank CRAR',q("SELECT value_num FROM metric WHERE metric_id='bank_capital'")/q("SELECT value_num FROM metric WHERE metric_id='bank_rwa'"),v('S6 Bank Capital','B22'))
 with closing(sqlite3.connect(workflow)) as db, db:ck('workflow hash chain',lending.verify(db),True)
 return checks

def export_csv(path,destination):
 destination=Path(destination);destination.mkdir(exist_ok=True,parents=True)
 with closing(connect(path)) as db, db:
  for table in ['scope','scenario','metric','bank_quality','npa_movement','v_ecl','recovery','capital_stress','ews','sector','loan','loan_observation','ml_model','ml_observation','ml_prediction','shap_explanation','shap_contribution','application','evidence','reason','application_cashflow','audit_event','v_roll_rate','v_sector_quality','vintage','grade_migration','portfolio_stress','pd_metrics','ml_fairness','ml_drift','ml_importance','ml_calibration']:
   cur=db.execute('SELECT * FROM '+table)
   with (destination/(table+'.csv')).open('w',newline='',encoding='utf-8-sig') as f: w=csv.writer(f);w.writerow([x[0] for x in cur.description]);w.writerows(cur)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--workbook',type=Path,default=ROOT/'source/stage9_master.xlsx');p.add_argument('--output',type=Path,default=ROOT/'output');a=p.parse_args();build(a.workbook,a.output)
