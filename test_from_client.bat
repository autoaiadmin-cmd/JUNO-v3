@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo    JunoAgent 3.0 - Test Server Access (Run on Client PC)
echo ============================================================
echo.

REM Prompt for server IP
set /p SERVER_IP="Enter your server IP address (e.g., 192.168.1.100): "

if "%SERVER_IP%"=="" (
    echo [ERROR] No IP address entered
    pause
    exit /b 1
)

echo.
echo Testing connection to: %SERVER_IP%
echo.

REM Test 1: Ping
echo [1/5] Testing network connectivity (ping)...
ping -n 1 %SERVER_IP% >nul 2>&1
if errorlevel 1 (
    echo ✗ Cannot ping %SERVER_IP%
    echo   - Check if both PCs are on same network
    echo   - Check server IP is correct
) else (
    echo ✓ Network connectivity OK
)
echo.

REM Test 2: Port 8765
echo [2/5] Testing Backend API port (8765)...
powershell -Command "$t = Test-NetConnection -ComputerName '%SERVER_IP%' -Port 8765 -WarningAction SilentlyContinue -ErrorAction SilentlyContinue; if ($t.TcpTestSucceeded) { Write-Host '✓ Port 8765 is open and accessible' } else { Write-Host '✗ Port 8765 is blocked or service not running'; Write-Host '  Server firewall may be blocking this port' }" 2>nul
echo.

REM Test 3: Port 5173
echo [3/5] Testing Dashboard port (5173)...
powershell -Command "$t = Test-NetConnection -ComputerName '%SERVER_IP%' -Port 5173 -WarningAction SilentlyContinue -ErrorAction SilentlyContinue; if ($t.TcpTestSucceeded) { Write-Host '✓ Port 5173 is open and accessible' } else { Write-Host '✗ Port 5173 is blocked or service not running'; Write-Host '  Server firewall may be blocking this port' }" 2>nul
echo.

REM Test 4: API Health
echo [4/5] Testing Backend API response...
powershell -Command "try { $r = Invoke-WebRequest -Uri 'http://%SERVER_IP%:8765/api/health' -Method GET -TimeoutSec 5 -ErrorAction Stop; $data = $r.Content | ConvertFrom-Json; Write-Host '✓ Backend API is responding'; Write-Host ('  Version: ' + $data.version); Write-Host ('  Status: ' + $data.status) } catch { Write-Host '✗ Backend API not responding'; Write-Host ('  Error: ' + $_.Exception.Message) }" 2>nul
echo.

REM Test 5: Dashboard
echo [5/5] Testing Dashboard access...
powershell -Command "try { $r = Invoke-WebRequest -Uri 'http://%SERVER_IP%:5173' -Method GET -TimeoutSec 5 -ErrorAction Stop; if ($r.StatusCode -eq 200) { Write-Host '✓ Dashboard is accessible'; Write-Host '  Opening in browser...' } } catch { Write-Host '✗ Dashboard not accessible'; Write-Host ('  Error: ' + $_.Exception.Message); if ($_.Exception.Message -like '*refused*') { Write-Host '  Reason: Connection refused - service not running or firewall blocking' } elseif ($_.Exception.Message -like '*timeout*') { Write-Host '  Reason: Connection timeout - check network or firewall' } }" 2>nul
echo.

echo ============================================================
echo Test Summary
echo.
echo If all tests PASS:
echo   ^> Dashboard URL: http://%SERVER_IP%:5173
echo   ^> Open in browser to view JunoAgent dashboard
echo.
echo If tests FAIL:
echo   1. Verify server IP is correct: %SERVER_IP%
echo   2. Ensure server is running (start_juno.bat)
echo   3. Check server firewall (run open_firewall_ports.bat on server)
echo   4. Confirm both PCs on same network
echo   5. Run diagnose_network.bat on SERVER PC for details
echo ============================================================
echo.

set /p OPEN_BROWSER="Open dashboard in browser? (Y/N): "
if /i "%OPEN_BROWSER%"=="Y" (
    start http://%SERVER_IP%:5173
)

pause
