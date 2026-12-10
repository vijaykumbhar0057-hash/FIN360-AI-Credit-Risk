import csv,json,os,sys
from pathlib import Path
root=Path(__file__).resolve().parent
source=Path(r"C:\FIN360_AI\FIN360_Module2_Final\uci_integrated\powerbi")
try:
    schema=json.loads((root/"expected_schema.json").read_text(encoding="utf-8"))
    rows={}
    for name,cols in schema.items():
        p=source/(name+".csv")
        with p.open(encoding="utf-8-sig",newline="") as f:
            reader=csv.DictReader(f)
            if not set(cols)<=set(reader.fieldnames or []): raise ValueError(f"Missing columns: {name}")
            rows[name]=list(reader)
        if not rows[name]: raise ValueError(f"Empty: {name}")
        print(f"OK {name}: {len(rows[name])} rows")
    ds=rows["research_dataset"]
    expected={"uci350":(30000,6636),"uci573":(1000,300)}
    if len(ds)!=2 or {r["dataset_id"]:(int(r["rows"]),int(r["events"])) for r in ds}!=expected or any(r["scope"]!="GENUINE_HISTORICAL_RETAIL" or r["corporate_pd"]!="NOT ESTIMATED" for r in ds): raise ValueError("Unexpected historical dataset scope or counts")
    if len(rows["research_model"])!=6 or len(rows["research_check"])!=59 or any(r["status"]!="PASS" for r in rows["research_check"]): raise ValueError("Unexpected model/check count or failed validation")
    for t in rows:
        if any(r["dataset_id"] not in expected for r in rows[t]): raise ValueError(f"Unmatched dataset ID: {t}")
    print("Local CSV preflight passed. Opening the project; click Refresh in Power BI.")
    if os.name=="nt": os.startfile(str(root/"FIN360_Genuine_Research.pbip"))
    else: print("Open the PBIP using Power BI Desktop on Windows.")
except Exception as e:
    print("PRE-FLIGHT FAILED:",e);sys.exit(1)
