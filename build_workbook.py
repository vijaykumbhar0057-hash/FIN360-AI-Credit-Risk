"""Extend the preserved Stage 9 master. Requires artifact_tool; normal app/ETL does not."""
import json,sqlite3,sys
from pathlib import Path
from artifact_tool import Blob,SpreadsheetFile
from pipeline import ROOT,MAP,SCOPES
src=ROOT/'source/stage9_master.xlsx';dest=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'source/stage10_master.xlsx'
wb=SpreadsheetFile.import_xlsx(Blob.load(str(src)))
# Preserve inherited styling; new sheets use the same dark navy / teal family.
for name in ('S10 Dashboard','S10 Data Map','S10 Scenario View','S10 Integration','S10 Validation'):wb.worksheets.add(name)
num='#,##0.00;[Red](#,##0.00);"-"';pct='0.00%;[Red](0.00%);"-"';mult='0.00"x";[Red](0.00"x");"-"'
from string import ascii_uppercase as ABC

def tab(name,title,heads,widths,rows):
 s=wb.worksheets.get_item(name); last=ABC[len(heads)-1];s.merge_cells(f'A1:{last}1');s.get_range('A1').values=[[title]];s.get_range(f'A1:{last}1').format={'fill':'#17365D','font':{'bold':True,'color':'#FFFFFF','size':15},'row_height':29};s.merge_cells(f'A2:{last}2');s.get_range('A2').values=[['FIN360 AI | MODULE 2 • STAGE 10 | historical data / educational risk assumptions']];s.get_range(f'A2:{last}2').format={'font':{'color':'#475569','italic':True},'row_height':21};s.get_range(f'A4:{last}4').values=[heads];s.get_range(f'A4:{last}4').format={'fill':'#0F766E','font':{'bold':True,'color':'#FFFFFF'},'row_height':24,'wrap_text':True}
 for j,w in enumerate(widths):s.get_range(f'{ABC[j]}:{ABC[j]}').format.column_width=w
 for i,row in enumerate(rows,5):
  for j,x in enumerate(row):
   if x is None:continue
   cell=s.get_cell(i-1,j)
   if isinstance(x,str) and x.startswith('='):cell.formulas=[[x]];cell.format.font.color='#008000' if "'!" in x else '#000000'
   else:cell.values=[[x]];cell.format.font.color='#0000FF' if isinstance(x,(int,float)) else '#334155'
  if i%2==0:s.get_range(f'A{i}:{last}{i}').format.fill='#F0F5F7'
 s.get_range(f'A5:{last}{len(rows)+4}').format.row_height=21
 s.freeze_panes.freeze_rows(4)
 return s

def ref(s,c):return "='"+s+"'!"+c
rows=[['Historical public | Automotive Axles','LTM revenue (₹ Cr)',ref('Credit Dashboard','B8'),'Standalone; Sep 2026 retrospective'],['Historical public | Automotive Axles','LTM EBITDA (₹ Cr)',ref('Credit Dashboard','B9'),'Operating EBITDA'],['Illustrative | origination','Diagnostic score',ref('S2 Dashboard','B9'),'Not formal rating'],['Illustrative | origination','Evidence coverage',ref('S2 Dashboard','B6'),'Weighted factors'],['Illustrative | origination','Minimum moderate DSCR',ref('S9 Dashboard','B6'),'Includes additional revolver interest'],['Illustrative | origination','Loan request (₹ Cr)',ref('S9 Dashboard','B5'),'Not a real loan'],['Illustrative | origination','Loan ceiling (₹ Cr)',ref('S9 Dashboard','B8'),'Diagnostic only'],['Illustrative | origination','Funding gap (₹ Cr)',ref('S9 Dashboard','B9'),'Requires restructuring'],['Illustrative | later snapshot','12-month ECL (₹ Cr)',ref('S5 Dashboard','E8'),'Alternative impairment measure'],['Illustrative | later snapshot','Lifetime ECL (₹ Cr)',ref('S5 Dashboard','E9'),'Alternative impairment measure'],['Illustrative | later snapshot','RWA (₹ Cr)',ref('S9 Snapshot','B9'),'Ordinary unrated scenario'],['Illustrative | later snapshot','RAROC',ref('S9 Snapshot','B15'),'Not a pricing quote'],['Historical public | ICICI consolidated','Reported CRAR',ref('S6 Bank Capital','B24'),'Regulatory consolidated'],['Historical public | ICICI standalone','Reported GNPA',ref('S7 Bank Quality','D8'),'Customer assets'],['Historical public | ICICI standalone','Reported NNPA',ref('S7 Bank Quality','D9'),'Customer assets'],['Synthetic | Stage 3','PD test AUC',ref('S3 Dashboard','B10'),'Retail synthetic only'],['Synthetic | Stage 8','ML champion AUC',ref('S8 Dashboard','B9'),'Retail synthetic only'],['Illustrative | original application','Workflow route',ref('S9 Dashboard','B14'),'No sanction'],['Illustrative | corporate','Actual corporate PD',ref('S9 Snapshot','B17'),'Never map retail PD']]
s=tab('S10 Dashboard','01 | FIN360 AI • Integrated credit intelligence',['Data boundary','Metric','Value','Interpretation'],[43,37,24,52],rows);s.get_range('C5:C23').set_number_format(num)
for i in (8,16,17,18,19):s.get_range(f'C{i}').set_number_format(pct)
s.get_range('C9').set_number_format(mult)
# AUC ratios displayed as decimals; row map above deliberately separate scopes.
mp=[]
for k,sh,c,u,scope in MAP:mp.append([k,scope,sh,c,u,ref(sh,c)])
m=tab('S10 Data Map','02 | ETL source map and workbook links',['Metric key','Scope ID','Source sheet','Cell','Unit','Linked value'],[28,23,27,12,18,32],mp)
for r,(_,_,_,u,_) in enumerate(MAP,5):
 if u in ('fraction','multiple'):m.get_range(f'F{r}').set_number_format(pct if u=='fraction' else mult)
 elif u!='text':m.get_range(f'F{r}').set_number_format(num)
sc=[]
for i,n in enumerate(('Base','Moderate','Severe')):
 c='BCD'[i];sc.append([n,ref('S4 Dashboard',c+'7'),ref('S4 Dashboard',c+'13'),ref('S5 Dashboard',c+'5'),ref('S5 Dashboard',c+'8'),ref('S5 Dashboard',c+'9'),f'=D{i+5}*F{i+5}',ref('S6 Stress',c+'20'),ref('S7 Stress','K'+str(i+33)),ref('S7 EWS',c+'12')])
sc.append(['Weighted ECL only',None,None,'=SUM(D5:D7)','=SUMPRODUCT(D5:D7,E5:E7)','=SUM(G5:G7)','=SUM(G5:G7)',None,None,None])
a=tab('S10 Scenario View','03 | Scenario views — separate exposures, separate purposes',['Scenario','S4 EAD Cr','S4 LGD','S5 weight','S5 12m ECL Cr','S5 lifetime Cr','Weighted life Cr','Bank stress CRAR','Fictional GNPA','Corporate coverage'],[24,18,17,15,21,21,23,20,20,22],sc)
for col in 'CDFG':a.get_range(f'{col}5:{col}8').set_number_format(pct if col in 'CD' else num)
for col in 'HI':a.get_range(f'{col}5:{col}7').set_number_format(pct)
a.get_range('J5:J7').set_number_format(mult);a.get_range('B5:B7').set_number_format(num);a.get_range('E5:E8').set_number_format(num)
chart=a.charts.add('bar',a.get_range('A4:A7'));chart.title_text='ECL by scenario — ₹ crore';chart.has_legend=True
# Use explicit series, chart does not mix units.
chart.set_data(a.get_range('A4:A7'));series=chart.series.add('Lifetime ECL');series.category_formula="'S10 Scenario View'!$A$5:$A$7";series.formula="'S10 Scenario View'!$F$5:$F$7";chart.set_position('A11','G25')
integ=[['1','Credit appraisal','Credit Dashboard','corp_actual / corp_diagnostic','Historical statements and hypothetical repayment'],['2','Rating','S2 Dashboard','corp_diagnostic','Incomplete evidence; no actual grade'],['3','PD lab','S3 Dashboard','pd_lab','Synthetic model; actual UCI pending'],['4','Recovery and EAD','S4 Dashboard','corp_snapshot','Scenario loss conditional on default'],['5','ECL','S5 Dashboard','corp_snapshot','Annual scenario weights; not a real provision'],['6','Capital and pricing','S6 Dashboard','bank_capital / bank_stress','Actual bank vs illustrative risk'],['7','Monitoring','S7 Dashboard','bank_quality / portfolio','Actual asset quality vs synthetic loans'],['8','ML and SHAP','S8 Dashboard','ml_lab','Synthetic; no corporate predictions'],['9','Lending workflow','S9 Dashboard','workflow','Local simulated human review only'],['10','Integration','S10 Dashboard','all separated','ETL + SQLite + SQL + Power BI + Streamlit']]
t=tab('S10 Integration','04 | Stage lineage and refresh instructions',['Stage','Capability','Workbook entry','Scope','Boundary'],[10,29,29,35,61],integ);t.get_range('A16:E20').values=[['Refresh','Recalculate Stage 9 in Excel; save before extraction',None,None,None],['Database','Run pipeline.py with a new output path',None,None,None],['Power BI','Import generated CSVs; do not sum across scopes',None,None,None],['Streamlit','Local dashboard and review sandbox',None,None,None],['Security','No actual personal data, sanction or payment',None,None,None]];t.get_range('B16:B20').format.column_width=47
checks=[['ECL weighted 12m',"='S10 Scenario View'!E8",ref('S5 Dashboard','E8')],['ECL weighted lifetime',"='S10 Scenario View'!F8",ref('S5 Dashboard','E9')],['Scenario weights',"='S10 Scenario View'!D8",1],['Capital sum',"='S6 Bank Capital'!B7+'S6 Bank Capital'!B8+'S6 Bank Capital'!B14",ref('S6 Bank Capital','B15')],['Bank CRAR recomputation',"='S6 Bank Capital'!B15/'S6 Bank Capital'!B19",ref('S6 Bank Capital','B22')],['Project funding gap',"='S9 Applications'!D5-'S9 Applications'!E5-'S9 Decision'!F5",ref('S9 Decision','G5')],['Corporate PD',ref('S9 Snapshot','B17'),'NOT ESTIMATED'],['Actual decision',ref('S9 Dashboard','B16'),'NONE']]
rows=[]
for i,(label,f,e) in enumerate(checks,5):rows.append([label,f,e,f'=IF(B{i}=C{i},"PASS",IF(ISNUMBER(B{i}),IF(ABS(B{i}-C{i})<0.000001,"PASS","FAIL"),"FAIL"))' if i<11 else f'=IF(B{i}=C{i},"PASS","FAIL")'])
q=tab('S10 Validation','05 | Integration controls',['Check','Excel result','Reference','Status'],[38,29,29,17],rows);q.get_range('B5:C10').set_number_format(num)
q.get_range('A15:B17').values=[['Python baseline checks',len(json.loads((ROOT/'output/validation.json').read_text()))],['Python output','output/validation.json'],['Limits','Baseline only; not predictive validation']]
print('Export start',flush=True);SpreadsheetFile.export_xlsx(wb).save(str(dest));print('Exported',dest,flush=True)
try:wb.render({'sheet_name':'S10 Dashboard','range':'A1:D23','scale':1}).save(str(ROOT/'docs/dashboard_preview.png'));print('Rendered',flush=True)
except Exception as ex:print('Render unavailable',ex,flush=True)
