#!/bin/sh
# Evido launcher for macOS and Linux: double-click (macOS) or run ./Evido.command.
# Keep the window open while you use Evido; closing it stops Evido.
cd "$(dirname "$0")" || exit 1
if [ -x .venv/bin/python ]; then PY=.venv/bin/python
elif command -v python3 >/dev/null 2>&1; then PY=python3
else
  echo "Python 3 is not installed. Download it from https://www.python.org/downloads/"
  printf "Press Enter to close. "; read -r _; exit 1
fi
exec "$PY" -I -X utf8 .claude/skills/evido/tools/spustit.py "$@"
