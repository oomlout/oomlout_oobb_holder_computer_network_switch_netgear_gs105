@echo off
setlocal
cd /d "%~dp0"
python -B action_make_all.py %*
exit /b %errorlevel%
