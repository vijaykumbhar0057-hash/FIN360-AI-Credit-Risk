"""Compare native Excel output with the unchanged source workbook; read-only."""
from pathlib import Path
from xlsx_read import read_book
import sys
root=Path(__file__).resolve().parent
out=root/(sys.argv[1] if len(sys.argv)>1 else 'uci_integrated')
a=read_book(root/'source/stage10_master.xlsx'); b=read_book(out/'FIN360_Module2_Genuine_Research_Master.xlsx')
assert set(a)<=set(b) and len(b)==len(a)+4,'Missing baseline sheets or incorrect sheet count'
assert set(b)-set(a)=={'UCI Datasets','UCI Models','UCI Checks','UCI SHAP'},'Unexpected sheets'
fa={(s,c):v['formula'] for s,cells in a.items() for c,v in cells.items() if v['formula'] is not None}
fb={(s,c):v['formula'] for s in a for c,v in b[s].items() if v['formula'] is not None}
changes=[k for k in set(fa)|set(fb) if fa.get(k)!=fb.get(k)]
errors=[(s,c,v['value']) for s,cells in b.items() for c,v in cells.items() if v['type']=='e' and (s not in a or a[s].get(c,{}).get('type')!='e')]
print('Baseline sheets:',len(a),'Final sheets:',len(b),'Baseline formulas:',len(fa),'Final baseline formulas:',len(fb))
print('Formula text differences:',len(changes),'New Excel error cells:',len(errors))
if changes or errors:
    print('Review needed: Excel may normalize formula text on save. Do not replace the original.'); print('First differences:',changes[:10],errors[:10]);sys.exit(1)
print('PASS: all original formula text preserved, four research sheets added.')
