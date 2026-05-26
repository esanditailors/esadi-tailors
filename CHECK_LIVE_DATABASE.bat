@echo off
REM Opens the live-check page. It auto-refreshes every 5 seconds and shows the shared DB path/counts.
cd /d "%~dp0"
start "" "http://127.0.0.1:5000/live-check?nocache=%RANDOM%%RANDOM%"
exit /b 0
