@echo off
echo =====================================================
echo   JunoAgent 3.0 - Virtual Environment Setup
echo =====================================================
echo.

set PYTHON=C:\Users\Omkumbhar\AppData\Local\Programs\Python\Python314\python.exe

echo [1/4] Verifying Python...
"%PYTHON%" --version
if errorlevel 1 (
    echo [ERROR] Python not found at: %PYTHON%
    pause
    exit /b 1
)

echo.
echo [2/4] Creating main .venv...
if exist ".venv" rmdir /s /q ".venv"
"%PYTHON%" -m venv .venv
if errorlevel 1 (
    echo [ERROR] Failed to create main .venv
    pause
    exit /b 1
)
echo [OK] Main .venv created.

echo.
echo [3/4] Installing main requirements...
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
    echo [WARNING] Some packages may have failed. Check output above.
)
echo [OK] Main requirements installed.

echo.
echo [4/4] Creating client .venv...
if exist "client\.venv" rmdir /s /q "client\.venv"
"%PYTHON%" -m venv client\.venv
if errorlevel 1 (
    echo [ERROR] Failed to create client .venv
    pause
    exit /b 1
)
echo [OK] Client .venv created.

if exist "requirements_client.txt" (
    echo Installing client requirements...
    client\.venv\Scripts\python.exe -m pip install -r requirements_client.txt
    echo [OK] Client requirements installed.
)

echo.
echo =====================================================
echo   Setup complete!
echo   Run: start_juno.bat  to launch the application
echo =====================================================
pause
