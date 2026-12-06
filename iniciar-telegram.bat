@echo off
setlocal
cd /d "%~dp0"
py -u backend\demo_telegram.py
pause
