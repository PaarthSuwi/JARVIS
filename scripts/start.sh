#!/usr/bin/env bash
# ============================================================
# JARVIS Start Script (API server)
# ============================================================
set -e

# Activate venv if present
if [ -d ".venv" ]; then
    source .venv/bin/activate
fi

echo "🤖 Starting JARVIS API server..."
python main.py --mode api "$@"
