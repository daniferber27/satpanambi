@echo off
setlocal
cd /d "%~dp0"
set SAT_BIND_HOST=127.0.0.1
set PORT=3075
set SAT_DATA_DIR=%CD%\backend\database\demo
set SAT_UPLOAD_DIR=%CD%\uploads\incidencias-demo
set TURNSTILE_SITE_KEY=1x00000000000000000000AA
set TURNSTILE_SECRET_KEY=1x0000000000000000000000000000000AA
set TELEGRAM_BOT_TOKEN=9132796171:AAH1unhDPKXIS_QpRYaFgvwG3EGuCXQPnvg
set TELEGRAM_CHAT_ID=-5531760204
echo Abrir http://127.0.0.1:3075
echo Operador: dcivil.panambi / admin123
echo Modo academico: cuenta vecinal ficticia y CAPTCHA de prueba.
python -u backend\server_testing_final.py
pause
