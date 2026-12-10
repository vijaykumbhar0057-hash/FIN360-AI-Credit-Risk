import zipfile,xml.etree.ElementTree as E
from pathlib import Path
from collections import Counter
P=Path(__file__).resolve().parent
n={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'};tag='{'+n['m']+'}'
def read(path):
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None
  names=[s.attrib['name'] for s in E.fromstring(z.read('xl/workbook.xml')).find('m:sheets',n)]
  strings=[''.join(t.text or '' for t in x.iter(tag+'t')) for x in E.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
  fs={};vs={};errors=[];blank=[]
  for i,name in enumerate(names,1):
   root=E.fromstring(z.read(f'xl/worksheets/sheet{i}.xml'))
   for c in root.findall('.//m:c',n):
    key=(name,c.attrib['r']);f=c.find('m:f',n);v=c.find('m:v',n);v=v.text if v is not None else None;t=c.attrib.get('t')
    if t=='s' and v is not None:v=strings[int(v)]
    elif t=='inlineStr':v=''.join(x.text or '' for x in c.iter(tag+'t'))
    elif t not in ('str','e','b') and v is not None:
     try:v=float(v)
     except ValueError:pass
    vs[key]=v
    if f is not None:fs[key]=f.text
    if t=='e':errors.append((key,v))
    if f is not None and v is None and t not in ('str','inlineStr'):blank.append(key)
 return names,fs,vs,errors,blank
source=P.parent/'FIN360_AI_Module_2_Stage_8_ML_Master.xlsx';dest=P.parent/'FIN360_AI_Module_2_Stage_9_Lending_Master.xlsx'
if not source.exists():source=P/source.name
if not dest.exists():dest=P/dest.name
old,of,ov,oe,ob=read(source);new,nf,nv,ne,nb=read(dest)
print('Worksheets',len(old),len(new),'formulas',len(of),len(nf));print('Inherited formulas preserved',sum(nf.get(k)==v for k,v in of.items()),'/',len(of));print('errors',len(ne),ne[:10],'blank numeric',len(nb),nb[:10]);checks=[(r,nv.get(('S9 Checks',f'D{r}')),nv.get(('S9 Checks',f'B{r}')),nv.get(('S9 Checks',f'C{r}'))) for r in range(5,115)];print('Checks',Counter(x[1] for x in checks));print('Failures',[x for x in checks if x[1]!='PASS'][:25]);print('Dashboard',[(r,nv.get(('S9 Dashboard',f'B{r}'))) for r in range(5,23)])
assert new[:len(old)]==old and all(nf.get(k)==v for k,v in of.items()) and not ne and not nb and all(x[1]=='PASS' for x in checks)
assert nv['S9 Dashboard','B7']==nv['S9 Decision','D5'] and nv['S9 Dashboard','B14']=='HOLD_CONSENT'
print('PASS: workbook integrity, inherited formulas, baseline checks and dashboard')
