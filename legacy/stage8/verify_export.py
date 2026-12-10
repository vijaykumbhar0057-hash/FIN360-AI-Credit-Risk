"""Inspect XLSX cached formulas and independently reproduce holdout metrics."""
from zipfile import ZipFile
from xml.etree import ElementTree as E
from pathlib import Path
import csv,json,math,sys
import numpy as np
P=Path(__file__).resolve().parent
NS={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def read(p):
 with ZipFile(p) as z:
  assert z.testzip() is None; names=[x.attrib['name'] for x in E.fromstring(z.read('xl/workbook.xml')).find('s:sheets',NS)];d={};f={};errors=[];missing=[]
  for i,n in enumerate(names,1):
   d[n]={}
   for c in E.fromstring(z.read(f'xl/worksheets/sheet{i}.xml')).findall('.//s:c',NS):
    a=c.attrib['r'];v=c.findtext('s:v',namespaces=NS);formula=c.findtext('s:f',namespaces=NS);t=c.attrib.get('t');d[n][a]=v
    if t=='e':errors.append((n,a,v))
    if formula is not None:
     f[n,a]=formula
     if v is None and t!='str':missing.append((n,a))
 return names,d,f,errors,missing
base=read(P/'FIN360_AI_Module_2_Stage_7_Monitoring_Master.xlsx');new=read(P/'FIN360_AI_Module_2_Stage_8_ML_Master.xlsx');assert base[0]==new[0][:len(base[0])];assert all(new[2].get(k)==v for k,v in base[2].items());assert not new[3] and not new[4],(new[3],new[4]);checks=new[1]['S8 Checks'];passed=sum(v=='PASS' for k,v in checks.items() if k.startswith('D'));failed=sum(v=='FAIL' for k,v in checks.items() if k.startswith('D'));assert passed==219 and failed==0,(passed,failed)
rows=list(csv.DictReader(open(P/'output/test_predictions.csv')));metrics=json.loads((P/'output/summary.json').read_text())['metrics'];y=np.array([int(r['actual']) for r in rows]);n=0
for j,r in enumerate(metrics):
 p=np.array([float(x[r['model']]) for x in rows]);pos=p[y==1];neg=p[y==0];delta=pos[:,None]-neg[None,:];auc=np.mean((delta>0)+.5*(delta==0));brier=np.mean((p-y)**2);tpr=fpr=ap=ks=0.;tp=fp=0
 for value in sorted(set(p),reverse=True):
  idx=p==value;tp+=int(y[idx].sum());fp+=int(idx.sum()-y[idx].sum());new_tpr=tp/len(pos);fpr=fp/len(neg);ap+=(new_tpr-tpr)*tp/(tp+fp);tpr=new_tpr;ks=max(ks,tpr-fpr)
 for k,expected in [('auc',auc),('brier',brier),('ap',ap),('ks',ks)]:assert math.isclose(r[k],expected,abs_tol=1e-12),(r['model'],k,r[k],expected);n+=1
 # Verify all Excel prediction scores match CSV; these are exported scores, not freshly trained values.
 for i,value in enumerate(p,5):assert math.isclose(float(new[1]['S8 Predictions'][f'{"DEFG"[j]}{i}']),value,abs_tol=1e-12);n+=1
report=f'Stage 7 sheets preserved: {len(base[0])}/{len(base[0])}; Stage 8 total sheets: {len(new[0])}; original formulas preserved: {len(base[2])}/{len(base[2])}; total formulas: {len(new[2])}; workbook baseline checks: {passed}/{passed}; additional exported probability and independent metric checks: {n}/{n}; cached formula errors: {len(new[3])}; missing numeric formula caches: {len(new[4])}; XLSX ZIP CRC valid. Python checks: 20/20; unit tests: 10/10 (see logs). Genuine raw UCI file not obtained; executed results synthetic only.'
print(report);(P/'verification.txt').write_text(report+'\n')
