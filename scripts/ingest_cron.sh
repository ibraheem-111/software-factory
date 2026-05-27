#!/usr/bin/env bash
# Cron wrapper: ingest new Raw sources for THIS vault, on a schedule.
#
# Uses the shared venv at ~/obsidian-vualts/.venv and loads secrets from
# ~/obsidian-vualts/.env (which lives outside every vault repo, so it can't be
# committed). Commits the result only if all checks pass.
#
# Install (example: every 30 minutes, with a log). Replace <vault> with this
# vault's directory name; $HOME is expanded by cron's shell:
#   crontab -e
#   */30 * * * * $HOME/obsidian-vualts/<vault>/scripts/ingest_cron.sh >> $HOME/obsidian-vualts/<vault>/.ingest-cron.log 2>&1
set -euo pipefail

VAULT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VAULTS_ROOT="$(dirname "$VAULT_DIR")"
VENV="$VAULTS_ROOT/.venv"
ENV_FILE="$VAULTS_ROOT/.env"
PY="$VENV/bin/python"

stamp() { date -Is; }

if [ -f "$ENV_FILE" ]; then
  set -a; . "$ENV_FILE"; set +a
fi

if [ ! -x "$PY" ]; then
  echo "$(stamp) ERROR: venv python not found at $PY -- run scripts/setup_env.sh"; exit 1
fi
if [ -z "${OPENAI_API_KEY:-}" ]; then
  echo "$(stamp) ERROR: OPENAI_API_KEY not set (expected in $ENV_FILE)"; exit 1
fi

echo "$(stamp) ingest start: $VAULT_DIR"
"$PY" "$VAULT_DIR/scripts/ingest_openai.py" --commit
echo "$(stamp) ingest done"
