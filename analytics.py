"""Pure functions shared by Streamlit and tests. All scenario inputs are educational."""
from contextlib import closing
import math,sqlite3
from pathlib import Path
from pipeline import ROOT,connect,lending

def metrics(db,scope):
 return {k:v if v is not None else t for k,v,t in db.execute('SELECT metric_id,value_num,value_text FROM metric WHERE scope_id=?',(scope,))}
def single_loss(pd,term,limit,drawn,ccf,net_recovery,eir,time):
 vals=(pd,term,limit,drawn,ccf,net_recovery,eir,time)
 if not all(math.isfinite(x) for x in vals) or not 0<=pd<=1 or not 0<=ccf<=1 or not 0<=drawn<=limit or min(term,eir,time)<0:raise ValueError('Invalid parameters')
 ead=term+drawn+(limit-drawn)*ccf
 if ead<=0 or net_recovery>ead:raise ValueError('Positive EAD required; recovery must not exceed EAD in this simplified lab')
 loss=ead-net_recovery
 return {'ead':ead,'conditional_loss':loss,'lgd':loss/ead,'ecl':pd*loss/(1+eir)**time}
def ecl_stress(db,multiplier,severe_weight):
 if not 0<=multiplier<=10 or not 0<=severe_weight<=1:raise ValueError('Invalid multiplier or scenario weight')
 weights={'Base':(1-severe_weight)*2/3,'Moderate':(1-severe_weight)/3,'Severe':severe_weight}; result=[]
 for sc,weight in weights.items():
  survival=1.; annual=[]
  for y,p,tl,rl,df1,df2 in db.execute('SELECT year,conditional_pd,term_loss,rev_loss,term_df,rev_df FROM ecl_annual WHERE scenario=? ORDER BY year',(sc,)):
   pd=min(1,p*multiplier);m=survival*pd;annual.append(m*(tl*df1+rl*df2));survival*=1-pd
  result.append({'scenario':sc,'weight':weight,'ecl12':annual[0],'lifetime_ecl':sum(annual),'weighted_ecl12':weight*annual[0],'weighted_lifetime':weight*sum(annual),'cumulative_pd':1-survival})
 return result

def threshold(db,model,cutoff):
 if not 0<=cutoff<=1:raise ValueError('Invalid threshold')
 vals=db.execute('SELECT target,probability FROM ml_prediction JOIN ml_observation USING(row_id) WHERE model=?',(model,)).fetchall()
 if not vals:raise ValueError('Unknown model')
 tn=fp=fn=tp=0
 for y,p in vals:
  if y and p>=cutoff:tp+=1
  elif y:fn+=1
  elif p>=cutoff:fp+=1
  else:tn+=1
 return dict(tn=tn,fp=fp,fn=fn,tp=tp,precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None,accuracy=(tp+tn)/len(vals))
def bank_stress(db,loss,credit_growth,market_growth,operational_growth):
 if loss<0 or min(credit_growth,market_growth,operational_growth)<-1:raise ValueError('Invalid shocks')
 base=db.execute("SELECT cet1,total_capital,rwa FROM capital_stress WHERE scenario='Base'").fetchone()
 # RWA components in Stage 6 source baseline; extracted from separate metric rows.
 m=metrics(db,'bank_capital'); rwa=m['bank_credit_rwa']*(1+credit_growth)+m['bank_market_rwa']*(1+market_growth)+m['bank_operational_rwa']*(1+operational_growth)
 if rwa<=0:raise ValueError('RWA must be positive')
 cet=base[0]-loss;total=base[1]-loss;tier1=cet+m['bank_at1'];head=min(cet-rwa*.082,tier1-rwa*.097,total-rwa*.117)
 return dict(cet1=cet,total_capital=total,rwa=rwa,crar=total/rwa,cet1_ratio=cet/rwa,binding_headroom=head,injection=max(0,-head))
def review_demo(path,case,role,action):
 """Fixed fictional reviewers. No approval. Refuse changes if existing audit chain is inconsistent."""
 with closing(sqlite3.connect(path)) as db, db:
  if not lending.verify(db):raise ValueError('Audit integrity failed; review blocked')
  actor={'COMMITTEE':'DEMO_COMMITTEE','SENIOR_REVIEWER':'DEMO_CHECKER'}.get(role)
  if not actor:raise ValueError('Unknown simulated role')
  lending.review(db,case,actor,role,action)
  if not lending.verify(db):raise ValueError('Audit integrity failed')
