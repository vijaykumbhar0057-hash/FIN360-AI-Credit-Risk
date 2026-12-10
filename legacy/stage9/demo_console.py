"""Local command console for fictional fixtures; no real personal information."""
from contextlib import closing
import argparse,json,sqlite3
from pathlib import Path
from lending import fixtures,init,submit,review,verify
p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['list','submit','show','review','verify']);p.add_argument('--db',default='console.sqlite');p.add_argument('--case',choices=[x.case_id for x in fixtures()]);p.add_argument('--reviewer',choices=['senior','committee'],default='senior');p.add_argument('--note',choices=['REQUEST_EVIDENCE','RETURN_FOR_REWORK','ACKNOWLEDGE_REVIEW'],default='REQUEST_EVIDENCE');a=p.parse_args()
if a.action=='list':
 for x in fixtures():print(x.case_id,x.description)
else:
 if a.action in ('submit','show','review') and not a.case:p.error('--case is required')
 if a.action!='submit' and not Path(a.db).exists():p.error('Database not found; submit a fictional case first')
 with closing(sqlite3.connect(a.db)) as db, db:
  init(db)
  if a.action=='submit': print(json.dumps(submit(db,next(x for x in fixtures() if x.case_id==a.case)),indent=2))
  elif a.action=='show':
   row=db.execute('SELECT result FROM applications WHERE id=?',(a.case,)).fetchone();print(json.dumps(json.loads(row[0]),indent=2) if row else 'Not submitted')
  elif a.action=='review':
   actor,role=('DEMO_CHECKER','SENIOR_REVIEWER') if a.reviewer=='senior' else ('DEMO_COMMITTEE','COMMITTEE');review(db,a.case,actor,role,a.note);print('Simulated review recorded; no approval or route change')
  else:
   valid=verify(db);print('Audit chain: '+('PASS' if valid else 'FAIL'));raise SystemExit(0 if valid else 1)
