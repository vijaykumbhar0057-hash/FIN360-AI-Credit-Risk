from pathlib import Path
import ast
root = Path(__file__).resolve().parents[1]
files = [p for p in root.rglob('*.py') if not any(x in {'.git','.venv','__pycache__','data','output','source','uci_integrated'} for x in p.relative_to(root).parts)]
for p in files:
    ast.parse(p.read_text(encoding='utf-8-sig'), filename=str(p))
print(f'PASS: {len(files)} Python source files parsed. This is a syntax check, not financial validation.')
