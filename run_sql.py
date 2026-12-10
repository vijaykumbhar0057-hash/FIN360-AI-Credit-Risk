"""Execute the 15 fixed, read-only analytical SQL reports and export result CSVs."""
from contextlib import closing
import argparse,csv,sqlite3
from pathlib import Path
from pipeline import ROOT

def run(dbpath,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);sql=(ROOT/'sql/reports.sql').read_text(); statements=[];part=''
 for line in sql.splitlines():
  if line.lstrip().startswith('--'):continue
  part+=line+'\n'
  if sqlite3.complete_statement(part):statements.append(part);part=''
 if part.strip():raise ValueError('Incomplete statement')
 with closing(sqlite3.connect(Path(dbpath).resolve().as_uri()+'?mode=ro',uri=True)) as db, db:
  for i,query in enumerate(statements,1):
   cur=db.execute(query);data=cur.fetchall()
   with (out/f'report_{i:02}.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f);w.writerow([x[0] for x in cur.description]);w.writerows(data)
   print(f'Report {i:02}: {len(data)} rows')
 return len(statements)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--db',default=ROOT/'output/fin360.sqlite');p.add_argument('--output',default=ROOT/'output/sql_reports');a=p.parse_args();print('Reports executed:',run(a.db,a.output))
