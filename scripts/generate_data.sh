#!/usr/bin/env bash
# Story 1.1: generate a synthetic patient population with Synthea.
#
# The data itself is never committed. This script is the record of exactly
# how it was made, so anyone can reproduce the same population.
#
# Needs Java 17+. Downloads the Synthea jar on first run.
#
# Usage: scripts/generate_data.sh [population_size]

set -euo pipefail

POPULATION="${1:-200}"
SEED=42                 # patient seed: same seed, same patients
CLINICIAN_SEED=42       # clinician seed: same providers
REFERENCE_DATE=20261221 # "today" in the simulation, so reruns match
STATE="Utah"

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SYNTHEA_DIR="$ROOT/synthea"
JAR="$SYNTHEA_DIR/synthea-with-dependencies.jar"
JAR_URL="https://github.com/synthetichealth/synthea/releases/download/master-branch-latest/synthea-with-dependencies.jar"

mkdir -p "$SYNTHEA_DIR"
if [ ! -f "$JAR" ]; then
  echo "Downloading Synthea..."
  curl -sSL -o "$JAR" "$JAR_URL"
fi

# Start from an empty output folder so a rerun replaces the population
# instead of colliding with files from the last run.
rm -rf "$SYNTHEA_DIR/output"

# Force a UTF-8 locale. Without it, Java can't write file names for patients
# with accented names (e.g. "Victor" with an accent) and silently drops them.
export LC_ALL=C.UTF-8 LANG=C.UTF-8

# Java gets relative paths only: on Windows, Git Bash paths like /c/Users/...
# mean nothing to Java, but paths relative to the current folder work everywhere.
cd "$SYNTHEA_DIR"
java -Dfile.encoding=UTF-8 -Dsun.jnu.encoding=UTF-8 -jar synthea-with-dependencies.jar \
  -p "$POPULATION" \
  -s "$SEED" \
  -cs "$CLINICIAN_SEED" \
  -r "$REFERENCE_DATE" \
  --exporter.fhir.export true \
  --exporter.baseDirectory ./output \
  "$STATE"

COUNT=$(ls output/fhir/*.json 2>/dev/null | wc -l)
echo "FHIR bundles written to synthea/output/fhir: $COUNT files"
