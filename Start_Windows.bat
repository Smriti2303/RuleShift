@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto fail
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -c "import fastapi,uvicorn,openpyxl,httpx" >nul 2>&1
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto fail
)
echo Open http://127.0.0.1:8513 in your browser. Keep this window open.
start "" "http://127.0.0.1:8513"
".venv\Scripts\python.exe" -m uvicorn app:app --host 127.0.0.1 --port 8513
goto end
:fail
echo Setup failed. Install Python 3.11 or 3.12 and retry.
pause
:end
