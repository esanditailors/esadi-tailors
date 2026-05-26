@echo off
REM Esadi Tailors - Start TV Display with shared live database
REM Keep this file inside the same folder where app.py is located.

cd /d "%~dp0"

set "ESADI_SHARED_DIR=%LOCALAPPDATA%\EsadiTailors"
if not exist "%ESADI_SHARED_DIR%" mkdir "%ESADI_SHARED_DIR%"
set "ESADI_DB_PATH=%ESADI_SHARED_DIR%\esadi_tailors.db"

REM First run migration: if shared DB is missing, copy this folder DB into shared location.
if not exist "%ESADI_DB_PATH%" if exist "%~dp0esadi_tailors.db" copy /Y "%~dp0esadi_tailors.db" "%ESADI_DB_PATH%" >nul

set "BASE_URL=http://127.0.0.1:5000/tv-auto"
set "URL=%BASE_URL%?nocache=%RANDOM%%RANDOM%"

echo Starting Esadi Tailors TV Display...
echo Project folder: %cd%
echo Shared database: %ESADI_DB_PATH%
echo TV URL: %URL%
echo.

echo Closing any old Esadi Tailors server already using port 5000...
for /f "tokens=5" %%P in ('netstat -ano ^| findstr ":5000" ^| findstr "LISTENING"') do (
    taskkill /F /PID %%P >nul 2>nul
)

python -m pip show waitress >nul 2>nul
if errorlevel 1 (
    echo Installing waitress server...
    python -m pip install waitress
)

echo Starting local server on port 5000...
start "EsadiTailorsServer" /min cmd /c "set ESADI_DB_PATH=%ESADI_DB_PATH%&& python -m waitress --host=0.0.0.0 --port=5000 app:app"

echo Opening TV Display in full screen / kiosk mode...
timeout /t 7 /nobreak >nul

set "CHROME64=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
set "CHROME32=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
set "EDGE64=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
set "EDGE32=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
set "TV_PROFILE=%LOCALAPPDATA%\EsadiTailorsTVProfile"

if exist "%CHROME64%" (
    start "" "%CHROME64%" --kiosk --new-window --user-data-dir="%TV_PROFILE%" --disable-application-cache "%URL%"
    exit /b 0
)

if exist "%CHROME32%" (
    start "" "%CHROME32%" --kiosk --new-window --user-data-dir="%TV_PROFILE%" --disable-application-cache "%URL%"
    exit /b 0
)

if exist "%EDGE64%" (
    start "" "%EDGE64%" --kiosk --new-window --user-data-dir="%TV_PROFILE%" --disable-application-cache "%URL%"
    exit /b 0
)

if exist "%EDGE32%" (
    start "" "%EDGE32%" --kiosk --new-window --user-data-dir="%TV_PROFILE%" --disable-application-cache "%URL%"
    exit /b 0
)

REM Fallback: open with default browser if Chrome/Edge is not found.
start "" "%URL%"
exit /b 0
