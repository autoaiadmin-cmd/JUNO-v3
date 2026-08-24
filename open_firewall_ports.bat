@echo off
echo ============================================================
echo    JunoAgent 3.0 - Open Firewall Ports
echo ============================================================
echo.

REM Check if running as Administrator
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERROR] This script must be run as Administrator
    echo.
    echo Right-click and select "Run as administrator"
    pause
    exit /b 1
)

echo Opening firewall ports for JunoAgent server...
echo.

REM Backend API port
echo [1/2] Opening port 8765 (Backend API)...
netsh advfirewall firewall add rule name="JunoAgent Backend API" dir=in action=allow protocol=TCP localport=8765 >nul 2>&1
if errorlevel 1 (
    echo ⚠ Port 8765 rule may already exist or failed to add
) else (
    echo ✓ Port 8765 opened successfully
)

REM Frontend Dashboard port
echo [2/2] Opening port 5173 (Frontend Dashboard)...
netsh advfirewall firewall add rule name="JunoAgent Frontend Dashboard" dir=in action=allow protocol=TCP localport=5173 >nul 2>&1
if errorlevel 1 (
    echo ⚠ Port 5173 rule may already exist or failed to add
) else (
    echo ✓ Port 5173 opened successfully
)

echo.
echo ============================================================
echo Firewall Configuration Complete
echo.
echo Your server is now accessible from other PCs on the network.
echo.
echo Backend API:  http://YOUR_IP:8765
echo Dashboard:    http://YOUR_IP:5173
echo.
echo To find your IP, run: ipconfig
echo ============================================================
pause
