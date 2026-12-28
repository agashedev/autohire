@echo off
setlocal
set "ROOT=%~dp0.."
if not exist "%ROOT%\scripts\launch-windows.cmd" set "ROOT=%~dp0"
if not exist "%ROOT%\scripts\launch-windows.cmd" (
  echo [ERROR] Cannot locate AutoHire scripts\launch-windows.cmd.
  echo Extract the complete ZIP folder before running this launcher.
  pause
  exit /b 1
)
start "AutoHire - Startup Console" "%ComSpec%" /k ""%ROOT%\scripts\launch-windows.cmd" %*"
exit /b 0
