"""Headless branch smoke test with a deliberately minimal UI test double.
Not a Streamlit runtime or rendering test. Checks SQL, chart data preparation and page logic.
"""
import sys,runpy,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
PAGES=['Overview','Corporate appraisal','PD / LGD / EAD / ECL','Basel capital','NPA & early warning','Machine learning & SHAP','Digital lending review','Audit & validation']
class Fake(types.ModuleType):
 def __init__(self,page):super().__init__('streamlit');self.sidebar=self;self.page=page
 def radio(self,*args,**kw):return self.page
 def selectbox(self,label,options,index=0,**kw):return list(options)[index]
 def slider(self,label,min_value,max_value,value,step=None,**kw):assert min_value<=value<=max_value;return value
 def columns(self,n):return [self]*n
 def button(self,*args,**kw):return False
 def __getattr__(self,n):
  if n=='stop':raise RuntimeError('App stopped')
  if n.startswith('__'):raise AttributeError(n)
  return lambda *args,**kw:None
for page in PAGES:
 sys.modules['streamlit']=Fake(page);runpy.run_path(str(ROOT/'streamlit_app.py'),run_name='__main__');print('PASS headless branch:',page)
