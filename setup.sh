#!/usr/bin/env bash
# Helper setup script: creates venv and installs Python deps
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

PYTHON=$(command -v python3 || true)
if [ -z "$PYTHON" ]; then
  echo "python3 not found. Install Python 3.11 or 3.10 and retry." >&2
  exit 1
fi

VER=$($PYTHON -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "Found python major.minor: $VER"
MAJOR=$(echo "$VER" | cut -d. -f1)
MINOR=$(echo "$VER" | cut -d. -f2)

if [ "$MAJOR" -ge 3 ] && [ "$MINOR" -ge 12 ]; then
  echo "Note: You are using Python $VER. Some binary wheels (eg. pyarrow) may not be available for very new Python versions."
  echo "Recommend using Python 3.11 for best compatibility. Proceeding anyway..."
fi

echo "Creating virtualenv at .venv"
$PYTHON -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
echo "Installing Python dependencies from requirements.txt"
pip install -r requirements.txt || {
  echo "pip install failed. If errors mention 'pyarrow' or 'cmake', please install 'cmake' via Homebrew: 'brew install cmake' or switch to Python 3.11 and retry." >&2
  exit 1
}

echo "Setup complete. Activate with: source .venv/bin/activate" 
