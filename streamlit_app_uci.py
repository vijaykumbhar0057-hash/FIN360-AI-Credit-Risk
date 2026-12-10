"""Local Streamlit demonstration; no real borrower identifiers, underwriting, or sanctions."""
from contextlib import closing
import os,sqlite3,json,shutil
from pathlib import Path
import pandas as pd
import streamlit as st
from pipeline import ROOT,connect,lending
from analytics import metrics,single_loss,ecl_stress,threshold,bank_stress,review_demo
st.set_page_config(page_title='FIN360 AI | Credit Risk',layout='wide')
OUT=Path(os.environ.get('FIN360_OUTPUT',str(ROOT/'output'))); DB=OUT/'fin360.sqlite'; WORK=OUT/'workflow/demo.sqlite'
st.title('FIN360 AI | Credit Risk Intelligence')
st.caption('Module 2 • Educational financial analytics • No actual lending decision')
if not DB.is_file() or not WORK.is_file():
 st.error('Run python pipeline.py before opening the dashboard.');st.stop()
PAGES=['Overview','Corporate appraisal','PD / LGD / EAD / ECL','Basel capital','NPA & early warning','Machine learning & SHAP','Digital lending review','Audit & validation']
PAGES.append('Genuine UCI research')
page=st.sidebar.radio('Workspace',PAGES)
def query(sql,params=()):
 with closing(connect(DB)) as db, db:return pd.read_sql_query(sql,db,params=params)
def fmt(x,u):return f'{x:.2%}' if u=='pct' else f'{x:,.2f}x' if u=='x' else f'₹{x:,.2f} Cr' if u=='cr' else str(x)
def cards(items):
 cols=st.columns(len(items))
 for c,(label,value) in zip(cols,items):c.metric(label,value)
with closing(connect(DB)) as db, db:
 if page=='Overview':
  st.subheader('Separate data boundaries');st.dataframe(query('SELECT * FROM scope'),hide_index=True,use_container_width=True)
  a=metrics(db,'corp_diagnostic');b=metrics(db,'bank_capital');q=metrics(db,'bank_quality')
  cards([('Loan ceiling (hypothetical)',fmt(a['loan_ceiling'],'cr')),('CRAR (reported)',fmt(b['bank_crar'],'pct')),('GNPA (reported)',fmt(q['bank_gnpa'],'pct'))]);st.warning('Actual corporate PD not estimated; retail synthetic models are not used in underwriting.')
 elif page=='Corporate appraisal':
  st.subheader('Automotive Axles — historical financials');st.dataframe(query("SELECT metric_id,value_num,value_text,unit,source FROM metric WHERE scope_id='corp_actual'"),hide_index=True,use_container_width=True)
  a=metrics(db,'corp_diagnostic');cards([('Diagnostic score',f"{a['diagnostic_score']:.2f}/100"),('Evidence coverage',fmt(a['evidence_coverage'],'pct')),('Moderate DSCR',fmt(a['moderate_dscr'],'x'))]);st.info('Hypothetical original request. Scenario edits are a sandbox only, not a verified application.')
  case=lending.fixtures()[0];cash=st.slider('Year-one CFADS (₹ Cr)',0.,150.,float(case.cfads[0]));rate=st.slider('Term interest (%)',5.,20.,12.)/100
  from dataclasses import replace
  a=lending.assess(replace(case,cfads=(cash,*case.cfads[1:]),rate=rate));cards([('Diagnostic cap',fmt(a['diagnostic_cap'],'cr')),('Funding gap',fmt(a['funding_shortfall'],'cr')),('Min DSCR',fmt(a['dscr'],'x'))]);st.write(a['reason_codes']);st.line_chart(query("SELECT year,cfads,debt_service FROM application_cashflow WHERE case_id='DEMO-AA'").set_index('year'))
 elif page=='PD / LGD / EAD / ECL':
  st.subheader('PD statistical laboratory — synthetic only');st.dataframe(query('SELECT * FROM pd_metrics'),hide_index=True,use_container_width=True)
  st.subheader('Hypothetical economic recovery scenarios');st.dataframe(query('SELECT * FROM recovery'),hide_index=True,use_container_width=True)
  p=st.slider('Illustrative PD (%)',0.,100.,5.)/100;term=st.slider('Term EAD (₹ Cr)',1.,100.,64.);ccf=st.slider('Economic CCF (%)',0.,100.,25.)/100;rec=st.slider('Net PV recovery (₹ Cr)',0.,20.,15.); result=single_loss(p,term,40,20,ccf,rec,.1,1);cards([('EAD',fmt(result['ead'],'cr')),('LGD',fmt(result['lgd'],'pct')),('Single-period ECL',fmt(result['ecl'],'cr'))])
  st.subheader('Multi-period ECL — later exposure, fixed recovery schedules');m=st.slider('Conditional PD scale',.5,3.,1.);w=st.slider('Severe scenario weight (%)',0,40,10)/100;frame=pd.DataFrame(ecl_stress(db,m,w));cards([('12-month ECL',fmt(frame.weighted_ecl12.sum(),'cr')),('Lifetime ECL',fmt(frame.weighted_lifetime.sum(),'cr'))]);st.bar_chart(frame.set_index('scenario')[['weighted_ecl12','weighted_lifetime']]);st.dataframe(query('SELECT * FROM v_ecl ORDER BY scenario,year'),hide_index=True,use_container_width=True)
  st.caption('12-month and lifetime ECL are alternative accounting cases; do not add them. Actual borrower PD is unavailable.')
 elif page=='Basel capital':
  st.subheader('Historical regulatory consolidated capital');m=metrics(db,'bank_capital');cards([('Reported CET1',fmt(m['bank_cet1_reported'],'pct')),('Recomputed CET1',fmt(m['bank_cet1_computed'],'pct')),('Reported CRAR',fmt(m['bank_crar'],'pct'))]);st.dataframe(query("SELECT metric_id,value_num,unit,source FROM metric WHERE scope_id='bank_capital'"),hide_index=True,use_container_width=True)
  st.subheader('Illustrative stress');loss=st.slider('CET1 depletion (₹ Cr)',0,200000,50000,5000);growth=st.slider('Credit RWA increase (%)',0,50,10)/100;v=bank_stress(db,loss,growth,.15,.05);cards([('Stressed CRAR',fmt(v['crar'],'pct')),('Binding headroom',fmt(v['binding_headroom'],'cr')),('Hypothetical injection',fmt(v['injection'],'cr'))]);st.dataframe(query('SELECT * FROM capital_stress'),hide_index=True,use_container_width=True)
  st.subheader('Later hypothetical corporate pricing snapshot');st.dataframe(query("SELECT metric_id,value_num,value_text,unit FROM metric WHERE scope_id='corp_snapshot'"),hide_index=True,use_container_width=True)
 elif page=='NPA & early warning':
  st.subheader('Actual bank asset quality — standalone customer assets');q=query('SELECT * FROM bank_quality ORDER BY period');st.line_chart(q.set_index('period')[['gnpa_ratio','nnpa_ratio']]);st.dataframe(q,hide_index=True);st.dataframe(query('SELECT * FROM npa_movement'),hide_index=True)
  st.subheader('Hypothetical corporate watchlist');st.dataframe(query('SELECT * FROM ews'),hide_index=True)
  st.subheader('Fictional portfolio only');st.dataframe(query('SELECT * FROM v_sector_quality'),hide_index=True);st.dataframe(query('SELECT * FROM v_roll_rate'),hide_index=True);st.dataframe(query('SELECT * FROM vintage').pivot(index='cohort_month',columns='mob',values='cumulative_rate'));st.dataframe(query('SELECT * FROM grade_migration').pivot(index='from_grade',columns='to_grade',values='probability'));st.bar_chart(query('SELECT scenario,closing_ratio FROM portfolio_stress').set_index('scenario'));st.dataframe(query('SELECT * FROM portfolio_stress'),hide_index=True)
 elif page=='Machine learning & SHAP':
  st.warning('Synthetic held-out observations only; no actual borrower prediction. See Genuine UCI research for separately validated historical runs.')
  mm=query('SELECT * FROM ml_model');st.bar_chart(mm.set_index('model')[['cv_auc','test_auc']]);st.dataframe(mm,hide_index=True,use_container_width=True)
  model=st.selectbox('Model',mm.model.tolist(),index=3);cut=st.slider('Probability threshold',0.,1.,.5);st.json(threshold(db,model,cut));cal=query('SELECT lower_bound,mean_p,observed FROM ml_calibration WHERE model=?',(model,));st.line_chart(cal.set_index('lower_bound')[['mean_p','observed']]);st.dataframe(query('SELECT * FROM ml_fairness'),hide_index=True);st.dataframe(query('SELECT * FROM ml_drift'),hide_index=True);st.bar_chart(query('SELECT feature,mean_auc_drop FROM ml_importance').set_index('feature'))
  ident=st.selectbox('Synthetic SHAP record',query('SELECT row_id FROM shap_explanation').row_id.tolist());e=query('SELECT * FROM shap_explanation WHERE row_id=?',(ident,)).iloc[0];st.write(f'Background {e.background:.2%}; predicted sample probability {e.prediction:.2%}');st.bar_chart(query('SELECT feature,contribution FROM shap_contribution WHERE row_id=?',(ident,)).set_index('feature'))
 elif page=='Digital lending review':
  st.subheader('Predefined simulated applications');a=query('SELECT * FROM application');st.dataframe(a,hide_index=True,use_container_width=True);case=st.selectbox('Fictional case',a.case_id.tolist());st.dataframe(query('SELECT gate,status FROM evidence WHERE case_id=?',(case,)),hide_index=True);st.dataframe(query('SELECT reason_code FROM reason WHERE case_id=?',(case,)),hide_index=True)
  role=st.selectbox('Simulated independent review role',['SENIOR_REVIEWER','COMMITTEE']);action=st.selectbox('Review action',['REQUEST_EVIDENCE','RETURN_FOR_REWORK','ACKNOWLEDGE_REVIEW']);st.caption('No loan approval or disbursement action exists. Review event does not change the screening route.')
  if st.button('Record simulated review'):
   try:review_demo(WORK,case,role,action);st.success('Simulated review recorded and hash chain verified.')
   except (ValueError,sqlite3.Error) as ex:st.error(str(ex))
 elif page=='Genuine UCI research':
  from integrate_uci import render_research
  render_research(st, ROOT / 'uci_integrated' / 'fin360_uci.sqlite')
 elif page=='Audit & validation':
  st.subheader('Live local workflow audit (separate from frozen reporting data)')
  with closing(sqlite3.connect(WORK)) as w, w:
   ok=lending.verify(w);st.write('Hash chain:', 'PASS' if ok else 'FAIL');events=pd.read_sql_query('SELECT seq,body,hash FROM events ORDER BY seq DESC',w)
  st.dataframe(events,hide_index=True,use_container_width=True);checks=json.loads((OUT/'validation.json').read_text());st.metric('ETL baseline checks passed',sum(x['pass'] for x in checks));st.dataframe(pd.DataFrame(checks).astype(str),hide_index=True,use_container_width=True)
  st.caption('The hash chain is not immutable and roles are not authenticated. Do not enter real personal data.')
