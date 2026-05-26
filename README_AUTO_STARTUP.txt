# Esadi Tailors Auto Startup Setup

Use these files to make Esadi Tailors start automatically when Windows starts.

## Steps

1. Copy these 3 files into your Esadi Tailors project folder.
   The folder must contain `app.py`.

2. Right click `INSTALL_AUTO_STARTUP.bat` and choose:
   **Run as administrator** or simply double click it.

3. Restart the computer.

4. After Windows starts, the Esadi Tailors server will run automatically and open:
   http://127.0.0.1:5000

5. From phone, open the computer IP address:
   http://COMPUTER-IP:5000

## Manual test

Double click:

START_ESADI_TAILORS.bat

## Remove auto startup

Double click:

REMOVE_AUTO_STARTUP.bat

## Important

- Do not move the Esadi Tailors project folder after installing auto startup.
- If you move the project folder, run INSTALL_AUTO_STARTUP.bat again from the new folder.
- Windows Firewall must allow port 5000.
