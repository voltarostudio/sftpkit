#!/bin/sh
# Run the guard tests. Called by the pre-push hook; never push red.
set -e
cd "$(dirname "$0")/.."
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi
"$PY" -m pytest -q -p no:cacheprovider tests/guard
