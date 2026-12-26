#!/usr/bin/env bash
# Story 7.4: end a practice shift.
#
# Shows work you haven't committed or pushed, waits for your OK, stops the
# app, and restores clean data. It never commits, pushes, or deletes your
# work. Normally you press Clock out in the app (story 7.7). This is the
# backup, for when the app's page is stuck or its window was closed.
#
#   scripts/clock_out.sh

set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/shift_common.sh"

report_work() {
  local changed ahead
  if ! changed=$(git status --short 2>/dev/null); then
    echo "WARNING: git couldn't check for uncommitted work."
    return
  fi
  ahead=$(git rev-list --count '@{upstream}..HEAD' 2>/dev/null || echo 0)
  if [ -n "$changed" ]; then
    echo "NOT COMMITTED YET (safe on this computer, but not in git):"
    echo "$changed"
  else
    echo "All file changes are committed."
  fi
  if [ "$ahead" -gt 0 ]; then
    echo "NOT ON GITHUB YET: $ahead commit(s). To send them: git push"
  fi
  # Story 7.5: finished onboarding days that only exist on this computer.
  "$PY" scripts/onboarding_accounts.py --waiting || echo "WARNING: couldn't check your onboarding days (see above)."
}

# Stop only this app: the program must be listening on our port AND be
# "streamlit run app/main.py". Anything else on the port is left alone.
stop_app() {
  if command -v powershell.exe >/dev/null 2>&1; then
    powershell.exe -NoProfile -Command "
      Get-NetTCPConnection -LocalPort $PORT -State Listen -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique |
        ForEach-Object { Get-CimInstance Win32_Process -Filter \"ProcessId=\$_\" } |
        Where-Object { \$_.CommandLine -match 'streamlit run app[/\\\\]main\.py' } |
        ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }" </dev/null
  else
    local pid
    for pid in $(lsof -ti "tcp:$PORT" -sTCP:LISTEN 2>/dev/null); do
      ps -o args= -p "$pid" | grep -q 'streamlit run app/main\.py' && kill "$pid"
    done
  fi
  local try
  for try in 1 2 3 4 5; do
    app_running || return 0
    sleep 1
  done
  return 1
}

main() {
  step "1/3 Checking your work"
  enter_repo
  report_work

  step "2/3 Stopping the app"
  echo "The query log and any query you haven't saved to the library will be lost."
  if ! confirm "Ready to clock out?"; then
    echo "Still clocked in. Nothing was changed."
    return 0
  fi
  if app_running; then
    stop_app || stop "The app is still running. Press Ctrl+C in its window, then clock out again."
    echo "App stopped."
  else
    echo "The app wasn't running."
  fi

  step "3/3 Restoring clean data"
  if drill_active && ! confirm "A practice drill is active. Reset the data and END the drill?"; then
    echo "Data left as it is. Your drill will still be active next shift."
  else
    "$PY" scripts/reset_db.py || stop "The data reset failed (see above)."
  fi
  printf '\nClocked out. Nice work today.\n'
}

main "$@"; exit
