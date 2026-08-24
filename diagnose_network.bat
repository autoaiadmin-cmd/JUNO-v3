@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo    JunoAgent 3.0 - Network Connectivity Diagnosis
echo ============================================================
echo.

REM Get server IP
echo [1] Server IP Address
echo.
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4 Address"') do (
    set SERVER_IP=%%a
    set SERVER_IP=!SERVER_IP:~1!
    echo Your server IP: !SERVER_IP!
    goto :found_ip
)
:found_ip
echo.

REM Check if services are running
echo [2] Service Status
echo.
powershell -Command "$backend = Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue; if ($backend) { Write-Host '✓ Backend (port 8765) is running' } else { Write-Host '✗ Backend NOT running' }"
powershell -Command "$frontend = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue; if ($frontend) { Write-Host '✓ Frontend (port 5173) is running' } else { Write-Host '✗ Frontend NOT running' }"
echo.

REM Check if listening on correct interface
echo [3] Network Binding Check
echo.
powershell -Command "$conn = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue; if ($conn) { $addr = $conn.LocalAddress; if ($addr -eq '0.0.0.0' -or $addr -eq '::') { Write-Host '✓ Port 5173 bound to all interfaces (0.0.0.0)' } elseif ($addr -eq '127.0.0.1') { Write-Host '✗ Port 5173 bound to localhost ONLY (127.0.0.1)'; Write-Host '  Problem: Not accessible from network'; Write-Host '  Fix: Restart frontend with host: 0.0.0.0' } else { Write-Host ('⚠ Port 5173 bound to: ' + $addr) } } else { Write-Host '✗ Port 5173 not listening' }"
echo.

REM Check firewall rules
echo [4] Firewall Rules
echo.
powershell -Command "$rules = Get-NetFirewallRule -DisplayName '*Juno*' -Direction Inbound -ErrorAction SilentlyContinue; if ($rules) { Write-Host 'Found firewall rules:'; foreach ($r in $rules) { $port = Get-NetFirewallPortFilter -AssociatedNetFirewallRule $r -ErrorAction SilentlyContinue; if ($port) { Write-Host ('  ' + $r.DisplayName + ' - Port ' + $port.LocalPort + ' - ' + $r.Action) } } } else { Write-Host '✗ No JunoAgent firewall rules found'; Write-Host '  Run: open_firewall_ports.bat (as Administrator)' }"
echo.

REM Check Windows Firewall status
echo [5] Windows Firewall Status
echo.
powershell -Command "$profiles = Get-NetFirewallProfile; foreach ($p in $profiles) { if ($p.Enabled) { Write-Host ('  ' + $p.Name + ' Profile: ENABLED (blocking by default)') } else { Write-Host ('  ' + $p.Name + ' Profile: Disabled') } }"
echo.

REM Test local access
echo [6] Local Access Test (from this PC)
echo.
powershell -Command "try { $r = Invoke-WebRequest -Uri 'http://localhost:5173' -Method GET -TimeoutSec 3 -ErrorAction Stop; Write-Host '✓ Dashboard accessible locally (http://localhost:5173)' } catch { Write-Host '✗ Dashboard NOT accessible even locally'; Write-Host ('  Error: ' + $_.Exception.Message) }"
echo.

REM Provide network test URL
echo [7] Network Access Test URLs
echo.
echo Test these URLs from ANOTHER PC on your network:
echo.
if defined SERVER_IP (
    echo   Backend:  http://!SERVER_IP!:8765/api/health
    echo   Dashboard: http://!SERVER_IP!:5173
    echo.
    echo Run this command on another PC:
    echo   Test-NetConnection -ComputerName !SERVER_IP! -Port 5173
)
echo.

echo ============================================================
echo Diagnosis Complete
echo.
echo COMMON ISSUES:
echo.
echo Issue 1: Port 5173 bound to 127.0.0.1 (localhost only)
echo   Fix: Make sure vite.config.ts has "host: '0.0.0.0'"
echo   Then restart frontend (close and rerun npm run dev)
echo.
echo Issue 2: Firewall blocking port 5173
echo   Fix: Run open_firewall_ports.bat as Administrator
echo.
echo Issue 3: Vite not restarted after config change
echo   Fix: Close frontend window and restart start_juno.bat
echo.
echo Issue 4: Different network/subnet
echo   Fix: Ensure both PCs on same network (check ipconfig)
echo.
echo ============================================================
pause
