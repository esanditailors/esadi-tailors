@echo off
REM Install Esadi Tailors System + TV second display auto startup.

set "PROJECT_DIR=%~dp0"
set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "VBS_FILE=%STARTUP_DIR%\EsadiTailorsSecondDisplayAutoStart.vbs"

if not exist "%PROJECT_DIR%START_SYSTEM_AND_TV_SECOND_DISPLAY.bat" (
    echo ERROR: START_SYSTEM_AND_TV_SECOND_DISPLAY.bat not found.
    pause
    exit /b 1
)

> "%VBS_FILE%" echo Set WshShell = CreateObject("WScript.Shell")
>> "%VBS_FILE%" echo WshShell.CurrentDirectory = "%PROJECT_DIR%"
>> "%VBS_FILE%" echo WshShell.Run Chr(34) ^& "%PROJECT_DIR%START_SYSTEM_AND_TV_SECOND_DISPLAY.bat" ^& Chr(34), 0, False

echo DONE: PC eka on weddi system eka main screen eke, TV output eka second display eke auto open wenawa.
echo Close TV kiosk: Alt + F4
echo Startup file: %VBS_FILE%
pause
