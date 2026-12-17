#!/usr/bin/env bash
# Rebuild every number and figure. Needs the two raw inputs described in data/README.md.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data/work results figures
GW=data/raw/gillwiehl_repo
KE=data/raw/kenya_stove_166661/unzipped
python3 -I src/reproduce_gillwiehl.py "$GW" > data/work/reproduce.log
python3 -I src/decompose.py "$GW" > /dev/null
python3 -I src/kenya_rct.py "$KE" "$GW" > /dev/null
python3 -I src/reconcile_weights.py > /dev/null
python3 -I src/figures.py
python3 -m pytest -q tests
