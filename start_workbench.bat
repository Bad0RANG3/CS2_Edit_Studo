@echo off
chcp 65001 >nul
setlocal
set PYTHONUTF8=1
title CS2 HLAE Studio Workbench
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3.8+ not found in PATH. Please install Python and check "Add Python to PATH".
    pause
    exit /b 1
)

echo Starting CS2 HLAE Studio Workbench...
python -m workbench.server --port 17890
pause
endlocal
