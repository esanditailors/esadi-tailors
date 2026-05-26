@echo off
set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "VBS_FILE=%STARTUP_DIR%\EsadiTailorsSecondDisplayAutoStart.vbs"
if exist "%VBS_FILE%" del "%VBS_FILE%"
echo DONE: Second display auto startup removed.
pause
