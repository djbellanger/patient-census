#!/usr/bin/env bash
# Story 7.1: set up patient-census from a fresh clone.
#
# Works in Git Bash on Windows and in bash on Linux or macOS. Run it from
# anywhere; it finds the repo root itself. Safe to rerun.
#
#   scripts/setup.sh               set up everything, generating data if missing
#   scripts/setup.sh --regenerate  also regenerate the Synthea data

set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

step() { printf '\n== %s\n' "$1"; }
fail() { printf '\nSETUP STOPPED: %s\n' "$1" >&2; exit 1; }

# ---- 1. Prerequisites -------------------------------------------------------
step "1/6 Checking prerequisites"

# Python 3.10+. On Windows, "python3" can be a Microsoft Store placeholder
# that doesn't run anything, so each candidate must actually report a version.
PY=""
for candidate in python3 python "py -3"; do
  if $candidate -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
    PY="$candidate"; break
  fi
done
[ -n "$PY" ] || fail "Python 3.10 or newer not found. Install it from python.org (tick 'Add python.exe to PATH'), then open a new Git Bash window."
echo "Python:  $($PY --version 2>&1)  ($PY)"

command -v java >/dev/null 2>&1 || fail "Java not found. Install Java 17 or newer (for example Eclipse Temurin), then open a new Git Bash window."
JAVA_LINE=$(java -version 2>&1 | grep -i version | head -1)
JAVA_MAJOR=$(echo "$JAVA_LINE" | sed -E 's/.*version "([0-9]+)(\.([0-9]+))?.*/\1/')
[ "$JAVA_MAJOR" = "1" ] && JAVA_MAJOR=$(echo "$JAVA_LINE" | sed -E 's/.*version "1\.([0-9]+).*/\1/')
[ "${JAVA_MAJOR:-0}" -ge 17 ] 2>/dev/null || fail "Java 17 or newer needed; found: $JAVA_LINE"
echo "Java:    $JAVA_LINE"

command -v git >/dev/null 2>&1 || fail "Git not found."
echo "Git:     $(git --version)"

# ---- 2. Virtual environment -------------------------------------------------
step "2/6 Creating the Python virtual environment (.venv)"
[ -d .venv ] || $PY -m venv .venv
# Windows puts the venv's Python in Scripts/, Linux and macOS in bin/.
if [ -x .venv/Scripts/python.exe ]; then VPY=.venv/Scripts/python.exe; else VPY=.venv/bin/python; fi
"$VPY" --version

# ---- 3. Requirements --------------------------------------------------------
step "3/6 Installing requirements (first run takes a minute or two)"
"$VPY" -m pip install --quiet --disable-pip-version-check -r requirements.txt pytest
echo "Installed."

# ---- 4. Synthetic data ------------------------------------------------------
step "4/6 Generating synthetic patients with Synthea"
if [ "${1:-}" = "--regenerate" ] || ! ls synthea/output/fhir/*.json >/dev/null 2>&1; then
  scripts/generate_data.sh 2>&1 | grep -E "Records:|FHIR bundles|Downloading" || true
  ls synthea/output/fhir/*.json >/dev/null 2>&1 || fail "Synthea produced no data. Run scripts/generate_data.sh to see its full output."
else
  echo "Data already there ($(ls synthea/output/fhir/*.json | wc -l) files). Use --regenerate to rebuild it."
fi

# ---- 5. Load ----------------------------------------------------------------
step "5/6 Loading the reporting database (ETL)"
"$VPY" etl/load.py --input synthea/output/fhir --db data/census.db

# ---- 6. Tests ---------------------------------------------------------------
step "6/6 Running the tests"
"$VPY" -m pytest -q

printf '\nSETUP COMPLETE. Start the app with:\n\n    %s -m streamlit run app/main.py\n\n' "$VPY"
