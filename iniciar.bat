@echo off
setlocal
cd /d "%~dp0"
echo Iniciando SAT Inundaciones en http://localhost:3000
py backend\server_testing_final.py
pause
