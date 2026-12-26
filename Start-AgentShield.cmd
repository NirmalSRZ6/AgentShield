@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto missing
if not exist "frontend\node_modules\vite" goto missing
call npm.cmd --prefix frontend run build
if errorlevel 1 goto failed
".venv\Scripts\python.exe" backend\serve.py
if errorlevel 1 goto failed
exit /b 0
:missing
echo Install project dependencies as described in README.md first.
:failed
pause
exit /b 1
