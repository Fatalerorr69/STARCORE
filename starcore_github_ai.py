#!/usr/bin/env python3
import os,sys,subprocess
ROOT=sys.argv[1] if len(sys.argv)>1 else os.getcwd()
print("GitHub AI orchestrator stub - requires gh CLI and AI key")
try:
  out=subprocess.check_output(["gh","repo","list"], cwd=ROOT, text=True)
  print(out)
except Exception as e:
  print("gh CLI not available or not authenticated:", e)
