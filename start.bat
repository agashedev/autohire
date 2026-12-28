@echo off
setlocal
REM Always open a persistent console so startup errors remain visible.
start "AutoHire - Startup Console" "%ComSpec%" /k ""%~dp0scripts\launch-windows.cmd""
exit /b 0
