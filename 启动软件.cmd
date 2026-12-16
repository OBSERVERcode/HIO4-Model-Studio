@echo off
setlocal
cd /d "%~dp0HIO4 Studio" || exit /b 1
if not exist "%~dp0runtime\electron\electron.exe" (
  echo Source checkout. See README.en.md or download the win-x64 release.
  pause
  exit /b 1
)
start "" "%~dp0runtime\electron\electron.exe" .
