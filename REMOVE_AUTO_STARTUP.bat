@echo off
set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "VBS_FILE=%STARTUP_DIR%\EsadiTailorsAutoStart.vbs"

if exist "%VBS_FILE%" (
    del "%VBS_FILE%"
    echo DONE: Esadi Tailors auto-start removed.
) else (
    echo Auto-start file not found. Nothing to remove.
)

pause
