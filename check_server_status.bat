@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo    JunoAgent 3.0 - Server Status Dashboard
echo ============================================================
echo.

REM Check if server is running
echo [1] Server Process Status
echo.
powershell -Command "$p = Get-Process python -ErrorAction SilentlyContinue | Where-Object {$_.MainWindowTitle -like '*Juno*'}; if ($p) { Write-Host '✓ Backend is running (PID: ' $p.Id ')' } else { Write-Host '✗ Backend not running' }"
powershell -Command "$p = Get-Process node -ErrorAction SilentlyContinue | Where-Object {$_.CommandLine -like '*vite*'}; if ($p) { Write-Host '✓ Frontend is running' } else { Write-Host '✗ Frontend not running' }"
echo.

REM Check ports
echo [2] Port Status
echo.
powershell -Command "$p = Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue; if ($p) { Write-Host '✓ Port 8765 (Backend API) is listening' } else { Write-Host '✗ Port 8765 is not open' }"
powershell -Command "$p = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue; if ($p) { Write-Host '✓ Port 5173 (Dashboard) is listening' } else { Write-Host '✗ Port 5173 is not open' }"
echo.

REM Get server IP
echo [3] Server Network Address
echo.
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4 Address"') do (
    set SERVER_IP=%%a
    set SERVER_IP=!SERVER_IP:~1!
    echo Backend API:
    echo   - Internal: http://127.0.0.1:8765
    echo   - Network:  http://!SERVER_IP!:8765
    echo.
    echo Dashboard:
    echo   - Internal: http://localhost:5173
    echo   - Network:  http://!SERVER_IP!:5173
    goto :done_ip
)
:done_ip
echo.

REM Test API health
echo [4] API Health Check
echo.
powershell -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8765/api/health' -Method GET -TimeoutSec 3 -ErrorAction Stop; $data = $r.Content | ConvertFrom-Json; Write-Host '✓ API is responding'; Write-Host ('  Version: ' + $data.version); Write-Host ('  Status: ' + $data.status); if ($data.shadow_learner) { Write-Host ('  Shadow Learner Active: ' + $data.shadow_learner.is_active); Write-Host ('  Total Sessions: ' + $data.shadow_learner.total_observed_sessions) } } catch { Write-Host '✗ API not responding'; Write-Host ('  Error: ' + $_.Exception.Message) }"
echo.

REM Check database
echo [5] Database Status
echo.
if exist "data\juno_database.sqlite" (
    for %%A in ("data\juno_database.sqlite") do set SIZE_KB=%%~zA
    set /a SIZE_MB=!SIZE_KB! / 1024 / 1024
    echo ✓ Database exists: data\juno_database.sqlite
    echo   Size: !SIZE_MB! MB
) else (
    echo ⚠ Database not found (will be created on first run)
)
echo.

REM Check connected clients (requires API)
echo [6] Connected Clients
echo.
powershell -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8765/api/shadow/machines' -Method GET -TimeoutSec 3 -ErrorAction Stop; $data = $r.Content | ConvertFrom-Json; Write-Host ('✓ Total Machines: ' + $data.total); foreach ($m in $data.machines) { Write-Host ('  - ' + $m.machine_id + ' (' + $m.operator_name + ')') } } catch { Write-Host '⚠ Could not fetch client list (API may be offline)' }"
echo.

REM Recent sessions
echo [7] Recent Activity
echo.
powershell -Command "try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8765/api/shadow/observations' -Method GET -TimeoutSec 3 -ErrorAction Stop; $data = $r.Content | ConvertFrom-Json; $recent = $data.observations | Select-Object -First 5; Write-Host ('✓ Total Sessions: ' + $data.total); Write-Host '  Recent:'; foreach ($s in $recent) { $time = [DateTime]::Parse($s.completed_at).ToString('MM/dd HH:mm'); Write-Host ('    ' + $time + ' - ' + $s.machine_id + ' (' + $s.actions.Count + ' actions)') } } catch { Write-Host '⚠ Could not fetch sessions (API may be offline)' }"
echo.

echo ============================================================
echo Status Check Complete
echo.
echo Dashboard: http://localhost:5173
echo API Docs:  http://localhost:8765/docs
echo ============================================================
pause
