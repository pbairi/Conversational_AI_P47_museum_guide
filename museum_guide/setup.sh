#!/usr/bin/env bash
# Linux / macOS setup: creates .venv and installs dependencies.
#   bash setup.sh           full install (sentence-transformers + PyTorch, ~1-2 GB, falls back to lite if it fails)
#   bash setup.sh --lite    lightweight install, offline LSA embeddings only
set -e
cd "$(dirname "$0")"
PY="${PYTHON:-$(command -v python3 || command -v python)}"
[ -n "$PY" ] || { echo "Python 3.10+ not found. Install it first (e.g. sudo apt install python3 python3-venv python3-pip)."; exit 1; }
"$PY" -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
if [ "$1" = "--lite" ]; then
  pip install -r requirements-lite.txt
else
  pip install -r requirements.txt || { echo "Full install failed - falling back to the lightweight install."; pip install -r requirements-lite.txt; }
fi
echo
echo "Setup finished. Next:"
echo "  source .venv/bin/activate"
echo "  python chat.py --visitor alice --trace"
echo "  bash scripts/run_all.sh"
