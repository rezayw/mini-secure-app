#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"
echo "Running quick smoke checks..."
python3 -m py_compile app.py auth.py db.py file_utils.py
echo "Compiled successfully. Running pytest (only light tests)."
pytest -q || { echo "pytest failed"; exit 1; }
echo "Smoke tests passed."
