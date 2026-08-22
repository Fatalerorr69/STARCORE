#!/usr/bin/env python3
import os, json, subprocess, sys, shutil, time
from datetime import datetime

def ts(): return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
def log(msg): print(f"[{ts()}] {msg}", flush=True)

def run(cmd, cwd=None):
    try:
        return subprocess.check_output(cmd, shell=True, cwd=cwd, stderr=subprocess.STDOUT, text=True)
    except subprocess.CalledProcessError as e:
        return e.output

ROOT = None
OWNER = None
MODE = None

IGNORE = {".git","modules","backups","telemetry",".github"}

def ensure_git_repo(path):
    if not os.path.isdir(os.path.join(path, ".git")):
        log(f"Init git repo: {path}")
        run(f"git init", cwd=path)
        run("git add -A", cwd=path)
        run('git commit -m "Initial commit by Starcore v11" || true', cwd=path)

def github_sync(root, owner, telemetry):
    log("GitHub sync start")
    results = []
    for name in sorted(os.listdir(root)):
        p = os.path.join(root, name)
        if not os.path.isdir(p): continue
        if name in IGNORE: continue

        ensure_git_repo(p)

        remote = run(f"git -C {p} remote get-url origin")
        if "fatal" in remote or remote.strip()=="":
            log(f"Creating repo on GitHub: {owner}/{name}")
            out = run(f'gh repo create {owner}/{name} --public --source="{p}" --remote=origin --push')
            results.append({"project":name,"result":"created_and_pushed","output":out})
        else:
            log(f"Pushing updates: {name}")
            run(f"git -C {p} add -A")
            run(f'git -C {p} commit -m "Starcore v11 sync" || true')
            run(f"git -C {p} branch -M main || true")
            out = run(f"git -C {p} push origin main --set-upstream || git -C {p} push")
            results.append({"project":name,"result":"pushed","output":out})

    fp = os.path.join(root,"github_sync.json")
    json.dump(results, open(fp,"w"), indent=2)
    telemetry["github_sync"] = fp
    log("GitHub sync done")

def pc_sync(root, telemetry):
    target = os.environ.get("STARCORE_PC_SYNC","")
    if not target:
        log("PC sync skipped (no STARCORE_PC_SYNC)")
        return
    log(f"PC sync to {target}")
    cmd = f'rsync -avz --delete --exclude ".git" "{root}/" "{target}/"'
    out = run(cmd)
    telemetry["pc_sync"] = out

def ai_analysis(root, telemetry):
    key = os.environ.get("OPENAI_API_KEY","")
    if not key:
        log("AI skipped (no OPENAI_API_KEY)")
        telemetry["ai"] = "missing_key"
        return

    log("AI analysis start")
    projects = []
    for name in sorted(os.listdir(root)):
        p = os.path.join(root,name)
        if not os.path.isdir(p): continue
        if name in IGNORE: continue
        projects.append(name)

    prompt = f"Analyze these projects: {projects}. Provide summary, risks, improvements."

    try:
        import openai
        openai.api_key = key
        resp = openai.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=[{"role":"user","content":prompt}]
        )
        text = resp["choices"][0]["message"]["content"]
    except Exception as e:
        text = f"AI error: {e}"

    fp = os.path.join(root,"ai_analysis.json")
    json.dump({"analysis":text}, open(fp,"w"), indent=2)
    telemetry["ai"] = fp
    log("AI analysis done")

def write_telemetry(root, telemetry):
    fp = os.path.join(root,"telemetry","run_summary_v11.json")
    json.dump(telemetry, open(fp,"w"), indent=2)
    log(f"Telemetry saved: {fp}")

def main():
    global ROOT, OWNER, MODE
    ROOT = sys.argv[sys.argv.index("--root")+1]
    OWNER = sys.argv[sys.argv.index("--owner")+1]
    MODE = sys.argv[sys.argv.index("--mode")+1]

    telemetry = {"root":ROOT,"owner":OWNER,"mode":MODE,"start":ts()}

    log("=== STARCORE ORCHESTRATOR v11 START ===")

    github_sync(ROOT, OWNER, telemetry)
    pc_sync(ROOT, telemetry)
    ai_analysis(ROOT, telemetry)

    telemetry["end"] = ts()
    write_telemetry(ROOT, telemetry)

    log("=== STARCORE ORCHESTRATOR v11 DONE ===")

if __name__ == "__main__":
    main()
