# Esadi Tailors Modern Live Pro

Modern tailor shop management system with Admin, Sales, Customer/TV display users, mobile/PWA support, and second-display TV output.

## Main features
- Admin dashboard with income and full management access
- Sales dashboard without income cards
- Customer/TV display user for order display only
- Customers, measurements, orders, payments, invoice, reminders and CSV export
- Live update check every 5 seconds for system, sales and TV display screens
- Uploaded Esadi Tailors logo added to login, sidebar, TV display and app icons
- Windows second-display startup scripts included
- PWA mobile app support and Android WebView APK source included
- Windows EXE/build scripts and Inno Setup script included

## Default login users
- Admin: `admin` / `admin123`
- Sales: `sales` / `sales123`
- Customer/TV: `customer` / `customer123`

Change these passwords before online hosting.

## Run on PC
Double click:

```text
START_ESADI_TAILORS.bat
```

Open manually:

```text
http://127.0.0.1:5000
```

## Run system + TV output on second display
Double click:

```text
START_SYSTEM_AND_TV_SECOND_DISPLAY.bat
```

Default second-display position is right side of the main monitor. If the TV is on the left side, edit the BAT file and change `TV_POS_X=1920` to `TV_POS_X=-1920`.

Install auto startup:

```text
INSTALL_SECOND_DISPLAY_AUTO_STARTUP.bat
```

Remove auto startup:

```text
REMOVE_SECOND_DISPLAY_AUTO_STARTUP.bat
```

TV output URL:

```text
http://127.0.0.1:5000/tv-auto
```

## Online hosting
Use the included deployment files:
- `Procfile`
- `wsgi.py`
- `start.sh`
- `render.yaml`
- `.env.example`

Set environment variables before deployment:
- `SECRET_KEY`
- `ADMIN_PASSWORD`
- `SALES_PASSWORD`
- `CUSTOMER_PASSWORD`
- `ESADI_DB_PATH` for persistent hosting database path

## Windows EXE / Setup file
Run on Windows:

```text
BUILD_WINDOWS_EXE.bat
```

Portable EXE output:

```text
dist\EsadiTailors\EsadiTailors.exe
```

To create a setup installer, install Inno Setup and compile:

```text
EsadiTailors_Setup.iss
```

## Android APK
The easiest option is PWA install from Chrome/Safari. Actual WebView APK source is included in:

```text
android_webview_source/EsadiTailorsWebView
```

Open it in Android Studio, change `APP_URL` in `MainActivity.java` to your online URL, then Build APK.
