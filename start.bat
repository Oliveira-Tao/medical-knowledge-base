@echo off
echo ============================================
echo   Medical Knowledge Base Assistant
echo ============================================
echo.
echo Starting server on http://localhost:8502
echo Press Ctrl+C to stop
echo.
cd /d "%~dp0"
python server.py
pause