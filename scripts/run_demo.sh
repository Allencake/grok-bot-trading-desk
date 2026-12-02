#!/usr/bin/env bash
# Run one research replay. This does not start a resident process.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="src${PYTHONPATH:+:$PYTHONPATH}"
if [[ "${TRADING_MODE:-paper}" != "paper" ]]; then
  echo "TRADING_MODE must be paper. This desk has no live order path." >&2
  exit 2
fi
python3 -m paperdesk demo
