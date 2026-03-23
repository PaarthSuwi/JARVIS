@echo off
REM ============================================================
REM JARVIS Start Script (Windows)
REM ============================================================

if exist .venv\Scripts\activate.bat (
    call .venv\Scripts\activate.bat
)

echo Starting JARVIS API server...
python main.py --mode api %*
