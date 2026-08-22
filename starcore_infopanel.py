#!/usr/bin/env python3
import os,json,html,sys,datetime
ROOT=sys.argv[1] if len(sys.argv)>1 else os.getcwd()
idx=os.path.join(ROOT,"project_index.json")
projects=[]
if os.path.exists(idx):
  projects=json.load(open(idx,"r",encoding="utf-8"))
rows=""
for p in projects:
  top = ", ".join([f"{e}:{c}" for e,c in p.get("top_extensions",[])])
  rows+=f"<tr><td>{html.escape(p.get('name',''))}</td><td>{p.get('file_count',0)}</td><td>{round(p.get('total_bytes',0)/1024/1024,2)} MB</td><td>{top}</td></tr>"
html_doc=f\"\"\"<!doctype html><html><head><meta charset='utf-8'><title>Starcore Infopanel</title></head><body><h1>Starcore Infopanel</h1><p>Generated: {datetime.datetime.utcnow().isoformat()}Z</p><table border=1><tr><th>Name</th><th>Files</th><th>Size</th><th>Top Ext</th></tr>{rows}</table></body></html>\"\"\"
open(os.path.join(ROOT,"starcore_infopanel.html"),"w",encoding="utf-8").write(html_doc)
print("Infopanel generated")
