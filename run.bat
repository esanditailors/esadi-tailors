@echo off
cd /d "%~dp0"
echo Closing any old Esadi Tailors server already using port 5000...
for /f "tokens=5" %%P in ('netstat -ano ^| findstr ":5000" ^| findstr "LISTENING"') do (
    taskkill /F /PID %%P >nul 2>nul
)
python app.py
pause
