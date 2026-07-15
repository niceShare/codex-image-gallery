@echo off
setlocal
set "URL=http://127.0.0.1:4177"

powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing -Uri '%URL%/api/config' -TimeoutSec 1 | Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
if %errorlevel% equ 0 (
  start "" "%URL%"
  exit /b 0
)

cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel% equ 0 (
  py -3 server.py --open
) else (
  python server.py --open
)
