@echo off
title JunoAgent Shadow Learner Daemon

REM Navigate to script directory
cd /d "%~dp0"

echo ========================================================
echo       JunoAgent 3.0 - Passive Shadow Learner Daemon
echo       Running in Background and Windows System Tray
echo ========================================================
echo.

REM Load environment variables from config.env if it exists
if exist "config.env" (
    echo [CONFIG] Loading configuration from config.env...
    for /f "tokens=* delims=" %%a in ('type config.env ^| findstr /v "^#" ^| findstr "="') do (
        set "%%a"
    )
    echo [CONFIG] Server URL: %JUNO_SERVER_URL%
    echo [CONFIG] Machine ID: %JUNO_MACHINE_ID%
    echo [CONFIG] Operator: %JUNO_OPERATOR_NAME%
    echo.
) else (
    echo [WARNING] config.env not found - using defaults
    echo.
)

REM Check if virtual environment exists
if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Python virtual environment not found!
    echo Please run setup_client.bat first to set it up.
    pause
    exit /b 1
)

REM Verify PIL / pillow is installed — reinstall silently if missing
echo [CHECK] Verifying dependencies...
.venv\Scripts\python.exe -c "from PIL import Image" >nul 2>&1
if errorlevel 1 (
    echo [FIX] PIL not found — installing pillow now...
    .venv\Scripts\python.exe -m pip install pillow --quiet
    if errorlevel 1 (
        echo [ERROR] Failed to install pillow. Please run setup_client.bat first.
        pause
        exit /b 1
    )
    echo [OK] pillow installed successfully.
) else (
    echo [OK] All dependencies verified.
)
echo.

echo [START] Launching Shadow Agent in system tray...
.venv\Scripts\python.exe run_shadow_agent.py
pause
