#!/usr/bin/env python3
import os, json, subprocess, sys, shutil, time
from datetime import datetime

def ts(): return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
def log(msg, level="INFO"): print(f"[{ts()}] {level} {msg}", flush=True)
def run(cmd, cwd=None, capture=False):
    try:
        if capture: return subprocess.check_output(cmd, shell=True, cwd=cwd, stderr=subprocess.STDOUT, text=True)
        subprocess.check_call(cmd, shell=True, cwd=cwd)
        return ""
    except subprocess.CalledProcessError as e:
        return getattr(e, 'output', str(e))

def detect_threads(): return max(1, os.cpu_count() or 1)

def ensure_git_repo(path):
    if not os.path.isdir(os.path.join(path, ".git")):
        run(f"git init", cwd=path)
        run("git add -A", cwd=path)
        run('git commit -m "Initial commit by Starcore Orchestrator v10" || true', cwd=path)

def ensure_remote_and_push(path, gh_owner):
    name = os.path.basename(path)
    # create remote repo if missing
    out = run(f"gh repo view {gh_owner}/{name} --json name -q .name", capture=True)
    if not out:
        run(f"gh repo create {gh_owner}/{name} --public --source=\"{path}\" --remote=origin --push", cwd=path)
        return "created_and_pushed"
    else:
        run("git add -A", cwd=path)
        run('git commit -m "Starcore sync" || true', cwd=path)
        run("git push origin HEAD:main --set-upstream || git push origin HEAD", cwd=path)
        return "pushed"

def index(root, telemetry):
    log("Indexing projects")
    projects=[]
    for name in sorted(os.listdir(root)):
        p=os.path.join(root,name)
        if not os.path.isdir(p) or name in ("modules","backups","telemetry",".github"): continue
        files=[]; total=0
        for dp,_,fn in os.walk(p):
            for f in fn:
                fp=os.path.join(dp,f)
                try: s=os.path.getsize(fp)
                except: s=0
                files.append(fp); total+=s
        ext={}
        for f in files:
            e=os.path.splitext(f)[1].lower() or "<none>"
            ext[e]=ext.get(e,0)+1
        top=sorted(ext.items(), key=lambda x:-x[1])[:6]
        projects.append({"name":name,"path":p,"file_count":len(files),"total_bytes":total,"top_extensions":top})
    fp=os.path.join(root,"project_index.json")
    json.dump(projects, open(fp,"w"), indent=2)
    telemetry["index"]={"file":fp,"projects":len(projects)}
    log(f"Index saved: {fp}")

def organize(root, telemetry):
    log("Organize (backup + move by rules)")
    rules={".md":"docs",".py":"src",".js":"src",".json":"config",".yml":"config",".yaml":"config",".ps1":"scripts"}
    actions=[]
    for name in sorted(os.listdir(root)):
        p=os.path.join(root,name)
        if not os.path.isdir(p) or name in ("modules","backups","telemetry",".github"): continue
        for dp,_,fn in os.walk(p):
            for f in fn:
                fp=os.path.join(dp,f)
                ext=os.path.splitext(f)[1].lower()
                if ext in rules:
                    tgt=os.path.join(os.path.dirname(fp), rules[ext], f)
                    if os.path.abspath(fp)!=os.path.abspath(tgt):
                        actions.append({"from":fp,"to":tgt})
    mapfile=os.path.join(root,f"organize_map_{int(time.time())}.json")
    json.dump(actions, open(mapfile,"w"), indent=2)
    backup=os.path.join(root,"backups",f"pre_organize_{int(time.time())}")
    os.makedirs(backup, exist_ok=True)
    for a in actions:
        rel=os.path.relpath(a["from"], root)
        dest=os.path.join(backup, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        try: shutil.copy2(a["from"], dest)
        except Exception as e: log(f"backup error {e}", "ERROR")
    for a in actions:
        os.makedirs(os.path.dirname(a["to"]), exist_ok=True)
        try: shutil.move(a["from"], a["to"])
        except Exception as e: log(f"move error {e}", "ERROR")
    telemetry["organize"]={"map":mapfile,"backup":backup,"actions":len(actions)}
    log("Organize done")

def static(root, telemetry):
    log("Static analysis (stub)")
    fp=os.path.join(root,"static_analysis.json")
    json.dump([], open(fp,"w"), indent=2)
    telemetry["static"]={"file":fp}

def vuln(root, telemetry):
    log("Vuln scan (stub)")
    fp=os.path.join(root,"vuln_scan.json")
    json.dump([], open(fp,"w"), indent=2)
    telemetry["vuln"]={"file":fp}

def ai(root, telemetry):
    log("AI analysis (stub)")
    fp=os.path.join(root,"ai_analysis.json")
    json.dump([], open(fp,"w"), indent=2)
    telemetry["ai"]={"file":fp}

def github_sync(root, telemetry, gh_owner):
    log("GitHub sync: ensure repos and push")
    results=[]
    for name in sorted(os.listdir(root)):
        p=os.path.join(root,name)
        if not os.path.isdir(p) or name in ("modules","backups","telemetry",".github"): continue
        ensure_git_repo(p)
        res=ensure_remote_and_push(p, gh_owner)
        results.append({"project":name,"result":res})
    fp=os.path.join(root,"github_sync.json")
    json.dump(results, open(fp,"w"), indent=2)
    telemetry["github"]={"file":fp,"count":len(results)}
    log(f"GitHub sync saved: {fp}")

def rsync_to_pc(root, telemetry, pc_user, pc_host, pc_path):
    log("Rsync to PC (requires SSH access)")
    # exclude .git to avoid pushing git objects
    cmd=f'rsync -avz --delete --exclude ".git" "{root}/" "{pc_user}@{pc_host}:{pc_path}/"'
    out=run(cmd)
    telemetry["rsync"]={"cmd":cmd,"output":out}
    log("Rsync finished")

def generate_ci(root, telemetry):
    log("Generating CI templates")
    wf=os.path.join(root,".github","workflows")
    os.makedirs(wf, exist_ok=True)
    open(os.path.join(wf,"codeql-analysis.yml"),"w").write("name: CodeQL Analysis\n")
    open(os.path.join(wf,"test-matrix.yml"),"w").write("name: Test Matrix\n")
    telemetry["ci"]={"dir":wf}
    log("CI templates created")

def generate_dashboard(root, telemetry):
    log("Generating dashboard")
    idx=os.path.join(root,"project_index.json")
    try: projects=json.load(open(idx))
    except: projects=[]
    rows=""
    for p in projects:
        top=", ".join([f"{e}:{c}" for e,c in p.get("top_extensions",[])])
        rows+=f"<tr><td>{p['name']}</td><td>{p['file_count']}</td><td>{round(p['total_bytes']/1024/1024,2)} MB</td><td>{top}</td></tr>"
    html=f"<!doctype html><html><head><meta charset='utf-8'><title>Starcore v10</title></head><body><h1>Starcore v10</h1><table border=1><tr><th>Name</th><th>Files</th><th>Size</th><th>Top Ext</th></tr>{rows}</table></body></html>"
    fp=os.path.join(root,"starcore_infopanel_v10.html")
    open(fp,"w").write(html)
    telemetry["dashboard"]={"file":fp}
    log(f"Dashboard saved: {fp}")

def write_telemetry(root, telemetry):
    tdir=os.path.join(root,"telemetry"); os.makedirs(tdir, exist_ok=True)
    fp=os.path.join(tdir,"run_summary_v10.json")
    json.dump(telemetry, open(fp,"w"), indent=2)
    log(f"Telemetry saved: {fp}")

def main():
    root=sys.argv[1] if len(sys.argv)>1 else os.getcwd()
    gh_owner=os.environ.get("STARCORE_GH_OWNER") or input("GitHub owner (user/org) to push repos to: ").strip()
    pc_sync_choice=os.environ.get("STARCORE_PC_SYNC","")  # format user@host:/path or empty
    telemetry={"root":root,"start":ts(),"cpu_threads":detect_threads()}
    log(f"Starting Orchestrator v10 at {root}")
    index(root, telemetry)
    organize(root, telemetry)
    static(root, telemetry)
    vuln(root, telemetry)
    ai(root, telemetry)
    github_sync(root, telemetry, gh_owner)
    if pc_sync_choice:
        parts=pc_sync_choice.split(":",1)
        if len(parts)==2:
            user_host=parts[0]; path=parts[1]
            if "@" in user_host:
                user,host=user_host.split("@",1)
                rsync_to_pc(root, telemetry, user, host, path)
    generate_ci(root, telemetry)
    generate_dashboard(root, telemetry)
    telemetry["end"]=ts()
    write_telemetry(root, telemetry)
    log("Orchestrator v10 finished", "OK")

if __name__=="__main__":
    main()
