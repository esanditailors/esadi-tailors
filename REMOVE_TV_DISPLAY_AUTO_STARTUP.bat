@echo off
REM Esadi Tailors - Remove TV Display Auto Startup

set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "VBS_FILE=%STARTUP_DIR%\EsadiTailorsTVDisplayAutoStart.vbs"

if exist "%VBS_FILE%" (
    del "%VBS_FILE%"
    echo DONE: TV Display auto-start removed.
) else (
    echo TV Display auto-start file not found. Nothing to remove.
)

echo.
pause
