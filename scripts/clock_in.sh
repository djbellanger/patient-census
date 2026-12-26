#!/usr/bin/env bash
# Story 7.4: start a practice shift.
#
# Gets the latest code, restores clean data, waits for your OK, then
# launches the app. Run it from anywhere; it finds the repo root itself.
# On Windows, double-click "Wasatch Patient Census" instead: it runs this
# with --launch, which skips the last question when the reset went well.
# Ends the shift too: when Clock out in the app stops it, this restores
# clean data (story 7.7).
#
#   scripts/clock_in.sh

set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/shift_common.sh"

open_browser() { "$PY" -m webbrowser "$URL" >/dev/null 2>&1 || true; }

# Everything runs inside main() so bash has read the whole file before
# "git pull" can replace it with a newer version.
main() {
  step "1/4 Patient Census folder"
  enter_repo

  step "2/4 Getting the latest code"
  # --ff-only: take new commits, but never start a merge on its own.
  git pull --ff-only || echo "WARNING: couldn't get the latest code (see above). Continuing with the code on this computer."

  step "3/4 Restoring clean data"
  if drill_active && ! confirm "A practice drill is active. Reset the data and END the drill?"; then
    echo "Data left as it is. Your drill is still active."
  else
    "$PY" scripts/reset_db.py || stop "The data reset failed (see above)."
  fi

  step "4/4 Launching the app"
  if [ "${1:-}" != "--launch" ] && ! confirm "Read the results above. Ready to launch the app?"; then
    echo "App not launched. Run this again when you're ready."
    return 0
  fi
  if app_running; then
    echo "The app is already running. Opening $URL"
    open_browser
    return 0
  fi
  echo "Keep this window open while you work. When you're done, press Clock out in the app."
  # localhost only: the app can delete saved library queries, so other
  # devices on the network must not be able to open it.
  "$PY" -m streamlit run app/main.py --server.port "$PORT" --server.address localhost
  local code=$?
  # Clock out in the app ends it with code 0. Anything else is a crash or Ctrl+C.
  [ "$code" -eq 0 ] || stop "The app closed without clocking out. Your saved work is safe."

  step "Clocking out: restoring clean data"
  if drill_active; then
    echo "A practice drill is active, so your data was left as it is for next shift."
  else
    "$PY" scripts/reset_db.py || stop "The data reset failed (see above)."
  fi
  echo "Clocked out. Nice work today."
}

main "$@"; exit
