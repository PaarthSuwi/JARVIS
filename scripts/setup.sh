#!/usr/bin/env bash
# ============================================================
# JARVIS Setup Script (Linux / macOS)
# ============================================================
set -e

echo ""
echo "🤖 JARVIS Setup"
echo "==============="

# Check Python
if ! command -v python3 &>/dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.11+"
    exit 1
fi

PY_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "✓ Python $PY_VERSION found"

# Create virtual environment
if [ ! -d ".venv" ]; then
    echo "→ Creating virtual environment..."
    python3 -m venv .venv
    echo "✓ .venv created"
else
    echo "✓ .venv already exists"
fi

# Activate
source .venv/bin/activate
echo "✓ Virtual environment activated"

# Install dependencies
echo "→ Installing dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "✓ Dependencies installed"

# Copy .env
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✓ .env created from .env.example"
    echo ""
    echo "⚠️  ACTION REQUIRED:"
    echo "   Edit .env and set your API_KEY"
    echo "   nano .env"
else
    echo "✓ .env already exists"
fi

# Create directories
mkdir -p data logs data/workspace
echo "✓ Directories created"

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Edit .env and add your API_KEY"
echo "  2. Run: source .venv/bin/activate"
echo "  3. Run: python main.py"
echo "  4. Open: http://localhost:8000/docs"
echo ""
