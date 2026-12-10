"""Verify inherited formula identity and final baseline workbook/DB values, no workbook editing."""
from contextlib import closing
import json,sqlite3,math,hashlib
from pathlib import Path
from xlsx_read import read_book
from pipeline import ROOT,MAP,validate,sha
src=ROOT/'source/stage9_master.xlsx';dst=ROOT/'source/stage10_master.xlsx'
a=read_book(src);b=read_book(dst)
fa={(s,c):x['formula'] for s,d in a.items() for c,x in d.items() if x['formula'] is not None};fb={(s,c):x['formula'] for s,d in b.items() for c,x in d.items() if x['formula'] is not None}
assert list(a)==list(b)[:len(a)] and all(fb.get(k)==v for k,v in fa.items())
err=[(s,c,x['value']) for s,d in b.items() for c,x in d.items() if x['type']=='e'];assert not err
missing_a={k for k in fa if a[k[0]][k[1]]['value'] is None};missing_b={k for k in fb if b[k[0]][k[1]]['value'] is None};assert missing_b==missing_a
assert all(b['S10 Validation']['D'+str(r)]['value']=='PASS' for r in range(5,13))
with closing(sqlite3.connect(ROOT/'output/fin360.sqlite')) as db, db:
 for i,(key,s,c,u,scope) in enumerate(MAP,5):
  expected=db.execute('SELECT COALESCE(value_num,value_text) FROM metric WHERE metric_id=?',(key,)).fetchone()[0];actual=b['S10 Data Map']['F'+str(i)]['value']
  assert math.isclose(actual,expected,rel_tol=1e-9,abs_tol=1e-8) if isinstance(expected,(int,float)) else actual==expected,(key,actual,expected)
 assert b['S10 Validation']['B15']['value']==len(json.loads((ROOT/'output/validation.json').read_text()))
 tables=db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone()[0];views=db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='view'").fetchone()[0]
checks=validate(ROOT/'output/fin360.sqlite',src,ROOT/'output/workflow/demo.sqlite');assert all(x['pass'] for x in checks)
print(f'Source worksheets: {len(a)}\nFinal worksheets: {len(b)}\nOriginal formulas exactly preserved: {len(fa)}\nFinal formulas: {len(fb)}\nFinal cached errors: {len(err)}\nInherited blank-result caches retained: {len(missing_a)}; new missing caches: {len(missing_b-missing_a)}\nExcel integration controls: 8/8\nExcel map-to-DB comparisons: {len(MAP)}/{len(MAP)}\nETL reconciliations: {len(checks)}/{len(checks)}\nNormalized tables: {tables}\nSQL views: {views}\nPower BI CSVs: {len(list((ROOT/"output/powerbi").glob("*.csv")))}\nWorkbook SHA-256: {sha(dst)}\nOriginal source SHA-256: {sha(src)}')
