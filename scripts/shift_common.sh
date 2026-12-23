# Story 7.4: helpers shared by clock_in.sh and clock_out.sh. Not run on its own.

PORT="${CENSUS_PORT:-8501}"
URL="http://localhost:$PORT"

step() { printf '\n== %s\n' "$1"; }
stop() { printf '\nSTOPPED: %s\n' "$1" >&2; exit 1; }

# Go to the repo root and find the virtual environment's Python.
enter_repo() {
  cd "$(dirname "${BASH_SOURCE[0]}")/.." || stop "Can't find the patient-census folder."
  pwd
  if [ -x .venv/Scripts/python.exe ]; then PY=.venv/Scripts/python.exe
  elif [ -x .venv/bin/python ]; then PY=.venv/bin/python
  else stop "The app isn't set up yet. Run scripts/setup.sh first."; fi
}

# Ask until the answer is y or n. No answer at all (closed input) means no.
confirm() {
  local answer
  while true; do
    printf '\n%s (y/n) ' "$1"
    read -r answer || { echo; return 1; }
    case "$answer" in
      [Yy]|[Yy][Ee][Ss]) return 0 ;;
      [Nn]|[Nn][Oo]) return 1 ;;
      *) echo "Please type y or n." ;;
    esac
  done
}

# Says only whether a drill is active, never what it changed.
drill_active() {
  "$PY" - <<'PYTHON'
import sqlite3, sys
from pathlib import Path
active = any(Path("data/drills").glob("*.json"))
if Path("data/census.db").exists():
    conn = sqlite3.connect("data/census.db")
    try:
        active = active or conn.execute("SELECT COUNT(*) FROM drill_log").fetchone()[0] > 0
    except sqlite3.Error:
        pass    # unreadable or no drill_log: the reset restores it
    conn.close()
sys.exit(0 if active else 1)
PYTHON
}

app_running() {
  "$PY" -c "import sys, urllib.request as u; sys.exit(u.urlopen(sys.argv[1] + '/_stcore/health', timeout=2).read() != b'ok')" "$URL" >/dev/null 2>&1
}
