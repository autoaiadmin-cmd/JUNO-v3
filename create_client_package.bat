@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo    JunoAgent 3.0 - Create Client Distribution Package
echo ============================================================
echo.

REM Check if PowerShell is available
powershell -Command "Write-Host 'PowerShell OK'" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] PowerShell not available
    pause
    exit /b 1
)

REM Get server IP
echo [1/6] Detecting your server IP address...
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4 Address"') do (
    set SERVER_IP=%%a
    set SERVER_IP=!SERVER_IP:~1!
    goto :found_ip
)
:found_ip
if defined SERVER_IP (
    echo       Found: %SERVER_IP%
) else (
    set SERVER_IP=192.168.1.100
    echo       Could not auto-detect, using default: %SERVER_IP%
)
echo.

REM Create temp directory
set PKG_DIR=JunoAgent_Client
set PKG_ZIP=JunoAgent_Client_Package.zip

echo [2/6] Creating package directory...
if exist "%PKG_DIR%" rmdir /s /q "%PKG_DIR%"
mkdir "%PKG_DIR%"
echo       OK - Created %PKG_DIR%
echo.

REM Copy minimal juno_core modules
echo [3/6] Copying Shadow Agent core modules...
mkdir "%PKG_DIR%\juno_core"
mkdir "%PKG_DIR%\juno_core\shadow"
mkdir "%PKG_DIR%\juno_core\automation"
mkdir "%PKG_DIR%\juno_core\models"

REM Copy essential files
xcopy /Y /Q "juno_core\__init__.py" "%PKG_DIR%\juno_core\" >nul
xcopy /Y /Q "juno_core\config.py" "%PKG_DIR%\juno_core\" >nul

xcopy /Y /Q "juno_core\shadow\*.py" "%PKG_DIR%\juno_core\shadow\" >nul
xcopy /Y /Q "juno_core\automation\*.py" "%PKG_DIR%\juno_core\automation\" >nul
xcopy /Y /Q "juno_core\models\*.py" "%PKG_DIR%\juno_core\models\" >nul

REM Copy startup scripts
xcopy /Y /Q "run_shadow_agent.py" "%PKG_DIR%\" >nul
xcopy /Y /Q "start_shadow_agent.bat" "%PKG_DIR%\" >nul
xcopy /Y /Q "setup_client.bat" "%PKG_DIR%\" >nul
xcopy /Y /Q "requirements_client.txt" "%PKG_DIR%\" >nul

REM Copy utility scripts
if exist "CLIENT\upload_missing_screenshots.py" (
    xcopy /Y /Q "CLIENT\upload_missing_screenshots.py" "%PKG_DIR%\" >nul
    xcopy /Y /Q "CLIENT\upload_missing_screenshots.bat" "%PKG_DIR%\" >nul
)

echo       OK - Copied core modules
echo.

REM Create customized config.env with detected IP
echo [4/6] Creating configuration file...
(
    echo # JunoAgent 3.0 - Client Configuration
    echo # Edit these values to connect to your central server
    echo.
    echo # ===== REQUIRED: Server Connection =====
    echo # Replace with your server's actual IP address
    echo JUNO_SERVER_URL=http://%SERVER_IP%:8765
    echo.
    echo # ===== REQUIRED: Client Identity =====
    echo # Unique machine identifier ^(e.g., SALES-PC-01, ACCOUNTS-DESK-02^)
    echo JUNO_MACHINE_ID=WORKSTATION-01
    echo.
    echo # Operator/user name ^(no spaces, use underscore^)
    echo JUNO_OPERATOR_NAME=John_Doe
) > "%PKG_DIR%\config.env"
echo       OK - Created config.env with server IP: %SERVER_IP%
echo.

REM Create README for clients
echo [5/6] Creating client README...
(
    echo ================================================================
    echo    JunoAgent 3.0 - Shadow Agent Client Installation
    echo ================================================================
    echo.
    echo QUICK START:
    echo   1. Edit config.env - Set your server IP, machine ID, and name
    echo   2. Run setup_client.bat - Installs Python dependencies
    echo   3. Run start_shadow_agent.bat - Starts tray agent
    echo.
    echo REQUIREMENTS:
    echo   - Python 3.9 or higher
    echo   - Windows 10 or higher
    echo   - Network access to server
    echo.
    echo SERVER CONNECTION:
    echo   Your server URL: http://%SERVER_IP%:8765
    echo   ^(Change in config.env if incorrect^)
    echo.
    echo CONFIGURATION:
    echo   Edit config.env before first run:
    echo   - JUNO_SERVER_URL: Your server address
    echo   - JUNO_MACHINE_ID: Unique identifier for this PC
    echo   - JUNO_OPERATOR_NAME: Your name
    echo.
    echo TESTING:
    echo   After starting agent, perform a test ERP entry.
    echo   Check system tray for notifications.
    echo   Verify session appears on server dashboard.
    echo.
    echo TROUBLESHOOTING:
    echo   - Cannot connect: Check firewall and server IP
    echo   - Dependencies error: Rerun setup_client.bat
    echo   - Python not found: Install from python.org
    echo.
    echo For full documentation, see CLIENT_DEPLOYMENT_GUIDE.md
    echo ================================================================
) > "%PKG_DIR%\README.txt"
echo       OK - Created README.txt
echo.

REM Create ZIP package
echo [6/6] Creating ZIP archive...
powershell -Command "Compress-Archive -Path '%PKG_DIR%\*' -DestinationPath '%PKG_ZIP%' -Force"
if errorlevel 1 (
    echo [ERROR] Failed to create ZIP package
    pause
    exit /b 1
)
echo       OK - Created %PKG_ZIP%
echo.

REM Cleanup temp directory
rmdir /s /q "%PKG_DIR%"

REM Show package info
for %%A in ("%PKG_ZIP%") do set SIZE_KB=%%~zA
set /a SIZE_KB=%SIZE_KB% / 1024

echo ============================================================
echo OK - Client Package Created!
echo.
echo Package: %PKG_ZIP%
echo Size: %SIZE_KB% KB
echo Server IP: %SERVER_IP%
echo.
echo DISTRIBUTION STEPS:
echo   1. Copy %PKG_ZIP% to each client PC
echo   2. Extract to C:\JunoAgent or any folder
echo   3. Users edit config.env with their details
echo   4. Users run setup_client.bat
echo   5. Users run start_shadow_agent.bat
echo.
echo NOTE: Make sure port 8765 is open on your firewall!
echo ============================================================
pause
