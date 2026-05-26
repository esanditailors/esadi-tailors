@echo off
REM Esadi Tailors - Install TV Display Auto Startup
REM Double click this file from the project folder. No admin usually needed.

set "PROJECT_DIR=%~dp0"
set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "VBS_FILE=%STARTUP_DIR%\EsadiTailorsTVDisplayAutoStart.vbs"
set "OLD_VBS_FILE=%STARTUP_DIR%\EsadiTailorsAutoStart.vbs"

if not exist "%PROJECT_DIR%app.py" (
    echo ERROR: app.py not found in this folder.
    echo Put this file inside the Esadi Tailors project folder and run again.
    pause
    exit /b 1
)

if not exist "%PROJECT_DIR%START_ESADI_TAILORS_TV_DISPLAY.bat" (
    echo ERROR: START_ESADI_TAILORS_TV_DISPLAY.bat not found.
    echo Please keep all files together in the same project folder.
    pause
    exit /b 1
)

echo Installing waitress if not already installed...
python -m pip install waitress

if exist "%OLD_VBS_FILE%" (
    echo Removing old normal auto-start file...
    del "%OLD_VBS_FILE%"
)

echo Creating TV Display auto-start file...
> "%VBS_FILE%" echo Set WshShell = CreateObject("WScript.Shell")
>> "%VBS_FILE%" echo WshShell.CurrentDirectory = "%PROJECT_DIR%"
>> "%VBS_FILE%" echo WshShell.Run Chr(34) ^& "%PROJECT_DIR%START_ESADI_TAILORS_TV_DISPLAY.bat" ^& Chr(34), 0, False

echo.
echo DONE: PC eka on weddi Esadi Tailors TV Display eka auto run wenawa.
echo Startup file created:
echo %VBS_FILE%
echo.
echo Test karanna: START_ESADI_TAILORS_TV_DISPLAY.bat double click karanna.
echo Kiosk/fullscreen browser close karanna: Alt + F4 press karanna.
echo.
pause
