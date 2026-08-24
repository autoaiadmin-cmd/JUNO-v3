@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo    JunoAgent 3.0 - Client Shadow Agent Setup
echo ============================================================
echo.

REM Navigate to script directory first
cd /d "%~dp0"

REM Auto-detect Python — try common install locations
set PYTHON=
for %%P in (
    "%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python310\python.exe"
) do (
    if exist %%P (
        if "!PYTHON!"=="" set PYTHON=%%~P
    )
)

REM Fall back to PATH python if none found above
if "!PYTHON!"=="" (
    where python >nul 2>&1
    if not errorlevel 1 (
        set PYTHON=python
    )
)

if "!PYTHON!"=="" (
    echo [ERROR] Python is not installed or not found.
    echo Download from: https://www.python.org/
    pause
    exit /b 1
)

echo [INFO] Using Python: !PYTHON!
"!PYTHON!" --version

REM Remove old venv if exists
if exist ".venv" (
    echo [1/4] Removing old virtual environment...
    rmdir /s /q ".venv" 2>nul
)

REM Create new venv using detected Python
echo [2/4] Creating Python virtual environment...
"!PYTHON!" -m venv .venv
if errorlevel 1 (
    echo [ERROR] Failed to create virtual environment
    pause
    exit /b 1
)
echo       OK - Virtual environment created

REM Upgrade pip using python -m pip (avoids pip.exe path issues on Windows)
echo [3/4] Upgrading pip...
.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel --quiet
if errorlevel 1 (
    echo [WARNING] pip upgrade had issues, continuing anyway...
)

REM Install client dependencies
echo [4/4] Installing Shadow Agent dependencies...
.venv\Scripts\python.exe -m pip install -r requirements_client.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo ============================================================
echo OK - Client Setup Complete!
echo.
echo IMPORTANT: Configure your server connection
echo.
echo Edit config.env and set:
echo   JUNO_SERVER_URL=http://YOUR_SERVER_IP:8765
echo   JUNO_MACHINE_ID=WORKSTATION-01
echo   JUNO_OPERATOR_NAME=Your_Name
echo.
echo Then run: start_shadow_agent.bat
echo ============================================================
pause
