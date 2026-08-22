#!/usr/bin/env python3
import os, json, subprocess, sys, time, shutil
from datetime import datetime

def ts(): return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
def log(msg, level="INFO"): print(f"[{ts()}] {level} {msg}", flush=True)

def run(cmd, cwd=None):
    try:
        return subprocess.check_output(cmd, shell=True, cwd=cwd, text=True)
    except subprocess.CalledProcessError as e:
        return e.output
    except Exception as e:
        return str(e)

def detect_cpu_threads():
    try:
        return max(1, os.cpu_count() or 1)
    except:
        return 1

def index(root, telemetry):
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
                files.append(fp); total += size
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
    telemetry["index"] = {"file": fp, "projects": len(out)}
    log(f"Index uložen: {fp}")

def organize(root, telemetry):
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
        try: shutil.copy2(a["from"], dest)
        except Exception as e: log(f"Backup error: {e}", "ERROR")

    for a in actions:
        os.makedirs(os.path.dirname(a["to"]), exist_ok=True)
        try: shutil.move(a["from"], a["to"])
        except Exception as e: log(f"Move error: {e}", "ERROR")

    telemetry["organize"] = {"map": mapfile, "backup": backup, "actions": len(actions)}
    log("Organizace dokončena")

def static(root, telemetry):
    log("Statická analýza (stub)…")
    fp = os.path.join(root,"static_analysis.json")
    json.dump([], open(fp,"w"), indent=2)
    telemetry["static"] = {"file": fp}
    log(f"Uloženo: {fp}")

def vuln(root, telemetry):
    log("Kontrola zranitelností (stub)…")
    fp = os.path.join(root,"vuln_scan.json")
    json.dump([], open(fp,"w"), indent=2)
    telemetry["vuln"] = {"file": fp}
    log(f"Uloženo: {fp}")

def ai(root, telemetry):
    log("AI analýza (stub)…")
    fp = os.path.join(root,"ai_analysis.json")
    json.dump([], open(fp,"w"), indent=2)
    telemetry["ai"] = {"file": fp}
    log(f"Uloženo: {fp}")

def github(root, telemetry):
    log("GitHub sync…")
    out = run("gh repo list --limit 50")
    fp = os.path.join(root,"github_repos.txt")
    open(fp,"w").write(out or "")
    telemetry["github"] = {"file": fp}
    log(f"Uloženo: {fp}")

def ci(root, telemetry):
    log("Generuji CI…")
    workflows = os.path.join(root,".github","workflows")
    os.makedirs(workflows, exist_ok=True)
    open(os.path.join(workflows,"codeql-analysis.yml"),"w").write(
        "name: CodeQL Analysis\non: [push, pull_request]\njobs:\n  analyze:\n    runs-on: ubuntu-latest\n"
    )
    open(os.path.join(workflows,"test-matrix.yml"),"w").write(
        "name: Test Matrix\non: [push, pull_request]\njobs:\n  test:\n    runs-on: ubuntu-latest\n"
    )
    telemetry["ci"] = {"dir": workflows}
    log("CI vygenerováno")

def dashboard(root, telemetry):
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
        "<title>Starcore Dashboard v9</title>"
        "<style>body{font-family:Arial,Helvetica,sans-serif;background:#111;color:#eee;padding:20px;}table{border-collapse:collapse;width:100%;}th,td{border:1px solid #444;padding:8px;text-align:left;}th{background:#222;}</style>"
        "</head><body>"
        "<h1>Starcore Dashboard v9</h1>"
        "<table>"
        "<tr><th>Name</th><th>Files</th><th>Size</th><th>Top Ext</th></tr>"
        f"{rows}"
        "</table>"
        "</body></html>"
    )

    fp = os.path.join(root,"starcore_infopanel_v9.html")
    open(fp,"w").write(html)
    telemetry["dashboard"] = {"file": fp}
    log(f"Dashboard uložen: {fp}")

def write_telemetry(root, telemetry):
    tdir = os.path.join(root,"telemetry")
    os.makedirs(tdir, exist_ok=True)
    fp = os.path.join(tdir,"run_summary_v9.json")
    json.dump(telemetry, open(fp,"w"), indent=2)
    log(f"Telemetry uložen: {fp}")

def main():
    root = sys.argv[1] if len(sys.argv)>1 else os.getcwd()
    telemetry = {"root": root, "cpu_threads": detect_cpu_threads(), "start": ts()}
    log(f"Spouštím Orchestrátor v9 v: {root}")

    index(root, telemetry)
    organize(root, telemetry)
    static(root, telemetry)
    vuln(root, telemetry)
    ai(root, telemetry)
    github(root, telemetry)
    ci(root, telemetry)
    dashboard(root, telemetry)

    telemetry["end"] = ts()
    write_telemetry(root, telemetry)
    log("HOTOVO v9", "OK")

if __name__=="__main__":
    main()
