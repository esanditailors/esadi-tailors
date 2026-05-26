@echo off
REM Esadi Tailors - Install Auto Startup
REM Run this file from inside the same folder where app.py is located.

set "PROJECT_DIR=%~dp0"
set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "VBS_FILE=%STARTUP_DIR%\EsadiTailorsAutoStart.vbs"

if not exist "%PROJECT_DIR%app.py" (
    echo ERROR: app.py not found in this folder.
    echo Please copy this file into your Esadi Tailors project folder and run again.
    pause
    exit /b 1
)

echo Installing waitress if not already installed...
python -m pip install waitress

echo Creating auto-start file...
> "%VBS_FILE%" echo Set WshShell = CreateObject("WScript.Shell")
>> "%VBS_FILE%" echo WshShell.CurrentDirectory = "%PROJECT_DIR%"
>> "%VBS_FILE%" echo WshShell.Run "cmd /c cd /d ""%PROJECT_DIR%"" ^&^& python -m waitress --host=0.0.0.0 --port=5000 app:app", 0, False
>> "%VBS_FILE%" echo WScript.Sleep 6000
>> "%VBS_FILE%" echo WshShell.Run "http://127.0.0.1:5000", 1, False

echo.
echo DONE: Esadi Tailors will auto run when Windows starts.
echo Startup file created:
echo %VBS_FILE%
echo.
echo To test now, double click START_ESADI_TAILORS.bat
echo.
pause
