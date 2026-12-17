@echo off
REM run_watch.bat - P04 daily watch runner (manual convenience)
set PY=C:\Users\user\AppData\Local\Programs\Python\Python313\python.exe
cd /d "%~dp0.."
%PY% scripts\watch.py >> outputs\watch_run.log 2>&1
exit /b %ERRORLEVEL%
