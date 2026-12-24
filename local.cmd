@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3.12 -m venv .venv
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install -r requirements.txt || goto error
"%PY%" setup_env.py || goto error
"%PY%" runtime.py || goto error
echo Edit DATABASE_URL in .env for your local PostgreSQL database. Save and close Notepad.
start /wait notepad.exe .env
"%PY%" -m alembic upgrade head || goto error
"%PY%" -m tools.provision || goto error
echo Open http://localhost:8000
"%PY%" -m uvicorn app.main:app --port 8000
exit /b 0
:error
echo Check Python 3.12, PostgreSQL connection and README.md
pause
exit /b 1
