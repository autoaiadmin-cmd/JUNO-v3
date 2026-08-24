@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo    JunoAgent 3.0 - Server Connection Test
echo ============================================================
echo.

REM Load config.env if exists
if exist "config.env" (
    for /f "tokens=* delims=" %%a in ('type config.env ^| findstr /v "^#" ^| findstr "="') do (
        set "%%a"
    )
    set SERVER_URL=!JUNO_SERVER_URL!
) else (
    echo Enter server URL ^(e.g., http://192.168.1.100:8765^):
    set /p SERVER_URL=
)

echo Testing connection to: %SERVER_URL%
echo.

REM Test 1: Ping server
echo [1/4] Testing network connectivity...
for /f "tokens=2 delims=:/" %%a in ("%SERVER_URL%") do set SERVER_HOST=%%a
for /f "tokens=1 delims=:" %%a in ("%SERVER_HOST%") do set SERVER_HOST=%%a
ping -n 1 %SERVER_HOST% >nul 2>&1
if errorlevel 1 (
    echo ✗ Cannot ping %SERVER_HOST%
    echo   Check network connection or server IP
) else (
    echo ✓ Network connectivity OK
)
echo.

REM Test 2: Port availability
echo [2/4] Testing port availability...
powershell -Command "$t = Test-NetConnection -ComputerName '%SERVER_HOST%' -Port 8765 -WarningAction SilentlyContinue; if ($t.TcpTestSucceeded) { Write-Host '✓ Port 8765 is open' } else { Write-Host '✗ Port 8765 is closed or blocked'; Write-Host '  Check firewall on server' }"
echo.

REM Test 3: API Health endpoint
echo [3/4] Testing API health endpoint...
powershell -Command "try { $r = Invoke-WebRequest -Uri '%SERVER_URL%/api/health' -Method GET -TimeoutSec 5 -ErrorAction Stop; $data = $r.Content | ConvertFrom-Json; Write-Host '✓ Backend is responding'; Write-Host ('  Version: ' + $data.version); Write-Host ('  Status: ' + $data.status) } catch { Write-Host '✗ Backend not responding'; Write-Host ('  Error: ' + $_.Exception.Message) }"
echo.

REM Test 4: Report session endpoint (test POST)
echo [4/4] Testing report-session endpoint...
powershell -Command "try { $body = @{ session_id='test'; machine_id='test'; actions=@() } | ConvertTo-Json; $r = Invoke-WebRequest -Uri '%SERVER_URL%/api/shadow/report-session' -Method POST -Body $body -ContentType 'application/json' -TimeoutSec 5 -ErrorAction Stop; Write-Host '✓ Report endpoint is accessible' } catch { if ($_.Exception.Response.StatusCode.value__ -eq 422) { Write-Host '✓ Report endpoint is accessible (validation error is expected)' } else { Write-Host '✗ Report endpoint failed'; Write-Host ('  Error: ' + $_.Exception.Message) } }"
echo.

echo ============================================================
echo Test Complete
echo.
echo If all tests pass, your client can connect to the server.
echo If tests fail, check:
echo   - Server is running ^(start_juno.bat^)
echo   - Firewall allows port 8765
echo   - Server IP is correct in config.env
echo ============================================================
pause
