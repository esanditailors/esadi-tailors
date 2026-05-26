@echo off
REM Esadi Tailors - start system on main screen and TV output on second display.
REM Default second screen position assumes TV/monitor is on the RIGHT side of main monitor.
REM If your TV is on the LEFT, edit TV_POS_X below to -1920.

set "TV_POS_X=1920"
set "TV_POS_Y=0"
set "TV_WIDTH=1920"
set "TV_HEIGHT=1080"

powershell -ExecutionPolicy Bypass -NoProfile -File "%~dp0START_SYSTEM_AND_TV_SECOND_DISPLAY.ps1" -TvPosX %TV_POS_X% -TvPosY %TV_POS_Y% -TvWidth %TV_WIDTH% -TvHeight %TV_HEIGHT%
