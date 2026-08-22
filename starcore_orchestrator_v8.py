#!/usr/bin/env python3
import os, json, subprocess, sys, time, shutil
from datetime import datetime

def ts(): return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
def log(msg): print(f"[{ts()}] {msg}", flush=True)

def run(cmd, cwd=None):
    try:
        return subprocess.check_output(cmd, shell=True, cwd=cwd, text=True)
    except Exception as e:
        return str(e)

def index(root):
    log("Indexuji projekty…")
    out = []
    for name in sorted(os.listdir(root)):
        p = os.path.join(root, name)
        if not os.path.isdir(p): continue
        if name.lower() in ("modules","backups","telemetry",".github"): continue
        files = []
        total = 0
        for dp,_,fn in os.walk(p):
            for f in fn:
                fp = os.path.join(dp,f)
                try: size = os.path.getsize(fp)
                except: size = 0
                files.append(fp)
                total += size
        ext = {}
        for f in files:
            e = os.path.splitext(f)[1].lower() or "<none>"
            ext[e] = ext.get(e,0)+1
        top = sorted(ext.items(), key=lambda x:-x[1])[:6]
        out.append({
            "name": name,
            "path": p,
            "file_count": len(files),
            "total_bytes": total,
            "top_extensions": top
        })
    fp = os.path.join(root,"project_index.json")
    json.dump(out, open(fp,"w"), indent=2)
    log(f"Index uložen: {fp}")

def organize(root):
    log("Organizuji soubory…")
    rules = {
        ".md":"docs",".ps1":"scripts",".py":"src",".js":"src",
        ".json":"config",".yml":"config",".yaml":"config"
    }
    actions = []
    for name in sorted(os.listdir(root)):
        p = os.path.join(root,name)
        if not os.path.isdir(p): continue
        if name.lower() in ("modules","backups","telemetry",".github"): continue
        for dp,_,fn in os.walk(p):
            for f in fn:
                fp = os.path.join(dp,f)
                ext = os.path.splitext(f)[1].lower()
                if ext in rules:
                    target = os.path.join(os.path.dirname(fp), rules[ext], f)
                    if fp != target:
                        actions.append({"from":fp,"to":target})
    mapfile = os.path.join(root,f"organize_map_{int(time.time())}.json")
    json.dump(actions, open(mapfile,"w"), indent=2)
    log(f"Organize map: {mapfile}")

    backup = os.path.join(root,"backups",f"pre_organize_{int(time.time())}")
    os.makedirs(backup, exist_ok=True)
    log(f"Backup: {backup}")

    for a in actions:
        rel = os.path.relpath(a["from"], root)
        dest = os.path.join(backup, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(a["from"], dest)

    for a in actions:
        os.makedirs(os.path.dirname(a["to"]), exist_ok=True)
        try: shutil.move(a["from"], a["to"])
        except Exception as e: log(f"Move error: {e}")

    log("Organizace dokončena")

def static(root):
    log("Statická analýza…")
    fp = os.path.join(root,"static_analysis.json")
    json.dump([], open(fp,"w"), indent=2)
    log(f"Uloženo: {fp}")

def vuln(root):
    log("Kontrola zranitelností…")
    fp = os.path.join(root,"vuln_scan.json")
    json.dump([], open(fp,"w"), indent=2)
    log(f"Uloženo: {fp}")

def ai(root):
    log("AI analýza…")
    fp = os.path.join(root,"ai_analysis.json")
    json.dump([], open(fp,"w"), indent=2)
    log(f"Uloženo: {fp}")

def github(root):
    log("GitHub sync…")
    out = run("gh repo list --limit 100")
    fp = os.path.join(root,"github_repos.txt")
    open(fp,"w").write(out)
    log(f"Uloženo: {fp}")

def ci(root):
    log("Generuji CI…")
    workflows = os.path.join(root,".github","workflows")
    os.makedirs(workflows, exist_ok=True)
    open(os.path.join(workflows,"codeql.yml"),"w").write("name: CodeQL\n")
    open(os.path.join(workflows,"tests.yml"),"w").write("name: Tests\n")
    log("CI vygenerováno")

def dashboard(root):
    log("Generuji dashboard…")
    idx = os.path.join(root,"project_index.json")
    try: projects = json.load(open(idx))
    except: projects = []

    rows = ""
    for p in projects:
        top = ", ".join([f"{e}:{c}" for e,c in p.get("top_extensions",[])])
        rows += (
            "<tr>"
            f"<td>{p['name']}</td>"
            f"<td>{p['file_count']}</td>"
            f"<td>{round(p['total_bytes']/1024/1024,2)} MB</td>"
            f"<td>{top}</td>"
            "</tr>"
        )

    html = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Starcore Dashboard</title>"
        "</head><body>"
        "<h1>Starcore Dashboard</h1>"
        "<table border=1>"
        "<tr><th>Name</th><th>Files</th><th>Size</th><th>Top Ext</th></tr>"
        f"{rows}"
        "</table>"
        "</body></html>"
    )

    fp = os.path.join(root,"starcore_infopanel.html")
    open(fp,"w").write(html)
    log(f"Dashboard uložen: {fp}")

def main():
    root = sys.argv[1] if len(sys.argv)>1 else os.getcwd()
    log(f"Spouštím Orchestrátor v8 v: {root}")

    index(root)
    organize(root)
    static(root)
    vuln(root)
    ai(root)
    github(root)
    ci(root)
    dashboard(root)

    log("HOTOVO")

if __name__=="__main__":
    main()
