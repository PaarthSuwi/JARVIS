#!/usr/bin/env bash
# ============================================================
# JARVIS Test Runner
# ============================================================
set -e

if [ -d ".venv" ]; then
    source .venv/bin/activate
fi

echo "🧪 Running JARVIS tests..."
python -m pytest tests/ -v --tb=short "$@"
