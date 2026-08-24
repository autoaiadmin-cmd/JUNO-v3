@echo off
REM Upload missing screenshots from client to server
REM This fixes the issue where past sessions were saved but screenshots weren't uploaded

echo.
echo ========================================
echo  Upload Missing Screenshots to Server
echo ========================================
echo.

cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    echo Using virtual environment Python...
    .venv\Scripts\python.exe upload_missing_screenshots.py
) else (
    echo Using system Python...
    python upload_missing_screenshots.py
)

echo.
echo Press any key to exit...
pause >nul
