#!/usr/bin/env bash
# ============================================================
# JARVIS Start Script (Terminal UI)
# ============================================================
set -e

if [ -d ".venv" ]; then
    source .venv/bin/activate
fi

echo "🤖 Starting JARVIS Terminal..."
python main.py --mode terminal
