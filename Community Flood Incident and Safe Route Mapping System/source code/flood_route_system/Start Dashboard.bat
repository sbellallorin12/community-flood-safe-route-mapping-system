@echo off
setlocal
cd /d "%~dp0"
if exist "data\network.json" (
  python web_app.py
) else (
  python web_app.py --load-sample
)
pause
