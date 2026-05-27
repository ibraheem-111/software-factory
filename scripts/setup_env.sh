#!/usr/bin/env bash
# Create the Python virtual environment shared by every Obsidian vault under
# ~/obsidian-vualts. Nothing is installed into the global/system environment.
#
# The ingest script is standard-library only, so this venv normally stays empty.
# If you ever add a dependency, install it INTO this venv, never globally:
#   ~/obsidian-vualts/.venv/bin/pip install <package>
set -euo pipefail

VAULT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VAULTS_ROOT="$(dirname "$VAULT_DIR")"
VENV="$VAULTS_ROOT/.venv"

if [ ! -d "$VENV" ]; then
  python3 -m venv "$VENV"
  echo "created shared venv: $VENV"
else
  echo "shared venv already exists: $VENV"
fi
echo "python: $("$VENV/bin/python" --version)"
echo
echo "Next: create $VAULTS_ROOT/.env with your key, e.g."
echo "  OPENAI_API_KEY=sk-..."
echo "(copy $VAULTS_ROOT/.env.example if present)"
