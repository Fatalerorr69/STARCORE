#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
for d in "$ROOT"/*; do
  [ -d "$d" ] || continue
  name=$(basename "$d")
  case "$name" in modules|backups|telemetry|.github) continue ;; esac
  git -C "$d" checkout -b starcore/auto-fixes || true
  # example fix: ensure README exists
  [ -f "$d/README.md" ] || echo "# $name" > "$d/README.md"
  git -C "$d" add -A
  git -C "$d" commit -m "chore: auto fixes by Starcore" || true
  git -C "$d" push origin HEAD || true
  gh pr create --title "Auto fixes: $name" --body "Automated fixes and CI updates" --base main || true
done
