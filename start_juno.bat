@echo off
echo =======================================================
echo          JUNOAGENT 3.0 ENTERPRISE ERP SUITE
echo =======================================================
echo.
echo [1/2] Starting Python Core Backend on http://127.0.0.1:8765...
start "Juno Backend" cmd /k "python run_backend.py"

echo [2/2] Starting Desktop UI Dashboard on http://localhost:5173...
cd juno_app
start "Juno Frontend UI" cmd /k "npm run dev"

timeout /t 3 /nobreak >nul
start http://localhost:5173

echo.
echo JunoAgent 3.0 is running!
echo Dashboard: http://localhost:5173
echo Backend API: http://127.0.0.1:8765/docs
echo =======================================================
