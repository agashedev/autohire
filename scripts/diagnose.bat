@echo off
REM ============================================================
REM  AutoHire self-test (Windows) - v7.5.16
REM  Double-click this ANYTIME to check whether the server is up
REM  and the ZAI_API_KEY is loaded. It polls http://localhost:8000
REM  for up to ~12 seconds, then prints a clear OK / FAIL summary.
REM  (The launcher start-windows.bat also pops this up automatically.)
REM ============================================================
setlocal
cd /d "%~dp0"

echo.
echo  AutoHire self-test
echo  ------------------
echo.

set tries=0
:poll
timeout /t 2 /nobreak >nul
curl -s http://localhost:8000/api/config > "%TEMP%\ah_cfg.json" 2>nul
if not errorlevel 1 goto up
set /a tries+=1
if %tries% lss 6 goto poll

echo  [FAIL] Server is NOT running on http://localhost:8000.
echo.
echo    The server process is not up. To start it:
echo       double-click  start-windows.bat
echo    or, in a cmd window inside the AutoHire folder:
echo       python scripts\server.py
echo.
echo    If you already started it, check its window for an error
echo    (port in use, Python crash, missing dependency).
echo.
pause
exit /b 1

:up
echo  [OK] Server is running on http://localhost:8000.
echo.
echo  Configuration reported by /api/config  (the key value itself is NOT shown):
type "%TEMP%\ah_cfg.json"
echo.
echo.
echo  How to read it:
echo     "zai_api_key": "set (N chars)"   = ready. Open http://localhost:8000/AutoHire.html
echo     "zai_api_key": "NOT SET ..."     = edit .env, fill ZAI_API_KEY, then RESTART the server.
echo.
pause
