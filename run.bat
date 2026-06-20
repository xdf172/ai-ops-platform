@echo off
cd /d "%~dp0"
title AI Ops Platform v2.0

echo.
echo +==============================================+
echo ^|     AI Operations Platform v2.0              ^|
echo +==============================================+
echo.

python -X utf8 -c "import fastapi,uvicorn,psutil,requests" >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing dependencies...
    pip install fastapi uvicorn psutil requests python-dotenv >nul 2>&1
    echo Done.
)

echo Starting services...
echo.
echo   AI Service : http://localhost:8000/health
echo   Monitor    : http://localhost:9090/api/status
echo   Dashboard  : http://localhost:8080
echo.
echo Close this window to stop all services.
echo ==============================================
echo.

python -X utf8 full_test.py
pause
