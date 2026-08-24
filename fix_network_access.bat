@echo off
echo ============================================================
echo    JunoAgent 3.0 - Fix Network Access
echo ============================================================
echo.

REM Check if running as Administrator
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [WARNING] Not running as Administrator
    echo           Firewall rules may fail to add
    echo.
    echo Right-click and "Run as administrator" for full fix
    echo.
    timeout /t 3 >nul
)

echo This script will:
echo   1. Stop running services
echo   2. Add firewall rules
echo   3. Restart services with correct network configuration
echo.
pause

REM Step 1: Kill existing processes
echo.
echo [1/4] Stopping existing services...
taskkill /FI "WindowTitle eq Juno Backend*" /F >nul 2>&1
taskkill /FI "WindowTitle eq Juno Frontend*" /F >nul 2>&1
timeout /t 2 >nul
echo       OK - Services stopped
echo.

REM Step 2: Add firewall rules
echo [2/4] Configuring Windows Firewall...
netsh advfirewall firewall delete rule name="JunoAgent Backend API" >nul 2>&1
netsh advfirewall firewall delete rule name="JunoAgent Frontend Dashboard" >nul 2>&1
netsh advfirewall firewall add rule name="JunoAgent Backend API" dir=in action=allow protocol=TCP localport=8765 >nul 2>&1
if errorlevel 1 (
    echo       ✗ Could not add port 8765 rule (run as Administrator)
) else (
    echo       ✓ Port 8765 opened
)

netsh advfirewall firewall add rule name="JunoAgent Frontend Dashboard" dir=in action=allow protocol=TCP localport=5173 >nul 2>&1
if errorlevel 1 (
    echo       ✗ Could not add port 5173 rule (run as Administrator)
) else (
    echo       ✓ Port 5173 opened
)
echo.

REM Step 3: Verify vite config
echo [3/4] Verifying Vite configuration...
findstr /C:"host: '0.0.0.0'" juno_app\vite.config.ts >nul
if errorlevel 1 (
    echo       ⚠ vite.config.ts may not have correct host setting
    echo       Should contain: host: '0.0.0.0'
) else (
    echo       ✓ Vite config has host: '0.0.0.0'
)
echo.

REM Step 4: Get server IP and display instructions
echo [4/4] Getting server network address...
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4 Address"') do (
    set SERVER_IP=%%a
    set SERVER_IP=!SERVER_IP:~1!
    goto :done_ip
)
:done_ip
echo       Your server IP: %SERVER_IP%
echo.

echo ============================================================
echo Configuration Complete!
echo.
echo NEXT STEPS:
echo.
echo 1. Start the server:
echo    ^> start_juno.bat
echo.
echo 2. Wait 15 seconds for services to start
echo.
echo 3. On this PC, verify local access:
echo    ^> Start http://localhost:5173
echo.
echo 4. On another PC, test network access:
echo    ^> Start http://%SERVER_IP%:5173
echo.
echo If step 4 fails, run diagnose_network.bat for details
echo ============================================================
pause
