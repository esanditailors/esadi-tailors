@echo off
REM Recommended: Start one server and open both System and TV Display using the SAME live database.

cd /d "%~dp0"

set "ESADI_SHARED_DIR=%LOCALAPPDATA%\EsadiTailors"
if not exist "%ESADI_SHARED_DIR%" mkdir "%ESADI_SHARED_DIR%"
set "ESADI_DB_PATH=%ESADI_SHARED_DIR%\esadi_tailors.db"
if not exist "%ESADI_DB_PATH%" if exist "%~dp0esadi_tailors.db" copy /Y "%~dp0esadi_tailors.db" "%ESADI_DB_PATH%" >nul

echo Starting Esadi Tailors System + TV Display...
echo Project folder: %cd%
echo Shared database: %ESADI_DB_PATH%
echo.

for /f "tokens=5" %%P in ('netstat -ano ^| findstr ":5000" ^| findstr "LISTENING"') do (
    taskkill /F /PID %%P >nul 2>nul
)

python -m pip show waitress >nul 2>nul
if errorlevel 1 (
    echo Installing waitress server...
    python -m pip install waitress
)

start "EsadiTailorsServer" /min cmd /c "set ESADI_DB_PATH=%ESADI_DB_PATH%&& python -m waitress --host=0.0.0.0 --port=5000 app:app"
timeout /t 6 /nobreak >nul

set "SYS_URL=http://127.0.0.1:5000?nocache=%RANDOM%%RANDOM%"
set "TV_URL=http://127.0.0.1:5000/tv-auto?nocache=%RANDOM%%RANDOM%"
set "CHROME64=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
set "CHROME32=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
set "EDGE64=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
set "EDGE32=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
set "SYS_PROFILE=%LOCALAPPDATA%\EsadiTailorsSystemProfile"
set "TV_PROFILE=%LOCALAPPDATA%\EsadiTailorsTVProfile"

if exist "%CHROME64%" (
    start "" "%CHROME64%" --new-window --user-data-dir="%SYS_PROFILE%" --disable-application-cache "%SYS_URL%"
    timeout /t 2 /nobreak >nul
    start "" "%CHROME64%" --kiosk --new-window --user-data-dir="%TV_PROFILE%" --disable-application-cache "%TV_URL%"
    exit /b 0
)
if exist "%CHROME32%" (
    start "" "%CHROME32%" --new-window --user-data-dir="%SYS_PROFILE%" --disable-application-cache "%SYS_URL%"
    timeout /t 2 /nobreak >nul
    start "" "%CHROME32%" --kiosk --new-window --user-data-dir="%TV_PROFILE%" --disable-application-cache "%TV_URL%"
    exit /b 0
)
if exist "%EDGE64%" (
    start "" "%EDGE64%" --new-window --user-data-dir="%SYS_PROFILE%" --disable-application-cache "%SYS_URL%"
    timeout /t 2 /nobreak >nul
    start "" "%EDGE64%" --kiosk --new-window --user-data-dir="%TV_PROFILE%" --disable-application-cache "%TV_URL%"
    exit /b 0
)
if exist "%EDGE32%" (
    start "" "%EDGE32%" --new-window --user-data-dir="%SYS_PROFILE%" --disable-application-cache "%SYS_URL%"
    timeout /t 2 /nobreak >nul
    start "" "%EDGE32%" --kiosk --new-window --user-data-dir="%TV_PROFILE%" --disable-application-cache "%TV_URL%"
    exit /b 0
)

start "" "%SYS_URL%"
start "" "%TV_URL%"
exit /b 0
