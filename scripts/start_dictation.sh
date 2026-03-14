#!/usr/bin/env bash

set -euo pipefail

PROJECT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
STATE_DIR="$HOME/.local/state/blahst-dictation"
LAUNCH_LOG="$STATE_DIR/popup-launch.log"

mkdir -p "$STATE_DIR"
printf '%s popup_launcher_invoked\n' "$(date '+%F %T')" >>"$LAUNCH_LOG"

PYTHON_BIN=""
for candidate in \
  "$HOME/.pyenv/versions/3.12.8/bin/python3" \
  "$(command -v python3 2>/dev/null || true)" \
  "/usr/bin/python3"
do
  if [[ -z "$candidate" || ! -x "$candidate" ]]; then
    continue
  fi
  if "$candidate" - <<'PY' >/dev/null 2>&1
import tkinter
PY
  then
    PYTHON_BIN="$candidate"
    break
  fi
done

if [[ -z "$PYTHON_BIN" ]]; then
  printf '%s popup_launcher_failed no_python_with_tkinter\n' "$(date '+%F %T')" >>"$LAUNCH_LOG"
  exit 1
fi

printf '%s popup_python=%s\n' "$(date '+%F %T')" "$PYTHON_BIN" >>"$LAUNCH_LOG"

nohup "$PYTHON_BIN" "$PROJECT_DIR/popup.py" >>"$LAUNCH_LOG" 2>&1 &
