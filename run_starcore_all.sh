#!/usr/bin/env bash
ROOT=$(cat "$HOME/.starcore_target_path")
python3 "$ROOT/starcore_orchestrator_v8.py" "$ROOT"
