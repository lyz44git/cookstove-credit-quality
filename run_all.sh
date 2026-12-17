#!/usr/bin/env bash
# Rebuild from the pinned public inputs described in data/README.md.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data/work/{tmp,mpl,cache} results figures
export MPLCONFIGDIR="$PWD/data/work/mpl" XDG_CACHE_HOME="$PWD/data/work/cache" TMPDIR="$PWD/data/work/tmp"
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
if [[ -z "${PYTHON:-}" && -x data/work/venv/bin/python3 ]]; then
    PYTHON="$PWD/data/work/venv/bin/python3"
fi
PYTHON="${PYTHON:-python3}"
GW=data/raw/gillwiehl_repo
KE=data/raw/kenya_stove_166661/unzipped
"$PYTHON" -IB src/reproduce_gillwiehl.py "$GW" "$KE" > data/work/reproduce.log
echo "Audit inputs verified and notebooks reproduced."
"$PYTHON" -IB src/decompose.py "$GW" > /dev/null
"$PYTHON" -IB src/kenya_rct.py "$KE" "$GW" > /dev/null
"$PYTHON" -IB src/reconcile_weights.py > /dev/null
"$PYTHON" -IB src/figures.py
"$PYTHON" -IB src/readme.py
echo "Portfolio, Nairobi analysis, reconciliation, figures and README rebuilt."
"$PYTHON" -IB -m pytest -p no:cacheprovider -q tests
