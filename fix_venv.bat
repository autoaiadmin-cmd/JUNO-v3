@echo off
cd /d "%~dp0"

echo [1/3] Force-reinstalling pywin32 to fix pywin32_bootstrap error...
.venv\Scripts\python.exe -m pip install pywin32 --force-reinstall --quiet

echo [2/3] Running pywin32 post-install hook...
for /r ".venv" %%f in (pywin32_postinstall.py) do (
    echo Running %%f
    .venv\Scripts\python.exe "%%f" -install
    goto :postinstall_done
)
:postinstall_done

echo [3/3] Reinstalling uvicorn and fastapi...
.venv\Scripts\python.exe -m pip install uvicorn fastapi --quiet

echo.
echo === Verification ===
.venv\Scripts\python.exe -m pip show uvicorn
.venv\Scripts\python.exe -c "import uvicorn; print('uvicorn OK:', uvicorn.__version__)"
echo.
echo Done. Run start_juno.bat to launch.
pause
