#!/usr/bin/env bash
# Regenerates ALL evidence on the machine it is run on (tests, transcripts, probes). Linux / macOS / Git Bash.
# Run from anywhere:  bash scripts/run_all.sh
set -e
cd "$(dirname "$0")/.."
if   [ -n "$PYTHON" ];            then PY="$PYTHON"
elif [ -x .venv/bin/python ];     then PY=.venv/bin/python
elif [ -x .venv/Scripts/python.exe ]; then PY=.venv/Scripts/python.exe     # Git Bash on Windows
else PY="$(command -v python3 || command -v python)"; fi
export PYTHONPATH=src
export PYTHONIOENCODING=utf-8
mkdir -p evidence
"$PY" --version | tee evidence/environment.txt
"$PY" -m pip freeze | grep -i -E "faiss|numpy|scikit-learn|sentence|torch|pytest" >> evidence/environment.txt || true
"$PY" -m pytest tests -v --junitxml=evidence/pytest_junit.xml 2>&1 | tee evidence/pytest_output.txt
"$PY" scripts/run_scenarios.py
"$PY" scripts/probe_limitations.py
"$PY" scripts/probe_dialogue_edges.py
echo "Evidence regenerated in ./evidence"
