@echo off
REM Build portable Windows EXE folder using PyInstaller.
REM Run this on a Windows PC with Python installed.
cd /d "%~dp0"
python -m pip install --upgrade pip
python -m pip install pyinstaller waitress Flask gunicorn
pyinstaller --noconfirm EsadiTailors.spec

echo.
echo DONE. Portable EXE folder will be here:
echo dist\EsadiTailors\EsadiTailors.exe
echo.
echo To create a Setup Installer, install Inno Setup and compile EsadiTailors_Setup.iss.
pause
