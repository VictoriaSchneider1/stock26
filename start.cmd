@echo off
setlocal
cd /d "%~dp0"
py -3.12 setup_env.py || goto error
docker compose up --build
if errorlevel 1 goto error
exit /b 0
:error
echo Please check Python 3.12, Docker Desktop, and README.md
pause
exit /b 1
