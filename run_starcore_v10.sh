#!/usr/bin/env bash
ROOT=$(cat "$HOME/.starcore_target_path")
# optionally set STARCORE_GH_OWNER and STARCORE_PC_SYNC env vars before running
python3 "$ROOT/starcore_orchestrator_v10.py" "$ROOT"
