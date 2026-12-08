@echo off
setlocal
cd /d "%~dp0"
set "APPDATA=%~dp0StoryReviewSave"
if not exist "%APPDATA%" mkdir "%APPDATA%"
where godot_console.exe >nul 2>nul
if errorlevel 1 (
  echo Godot is not on this computer's PATH. Ask Dot to open the review.
  pause
  exit /b 1
)
godot_console.exe --path "%~dp0." -- --school-blockout --daily-sandbox --compact-walking-hud --school-day-story
exit /b %errorlevel%
