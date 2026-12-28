@echo off
setlocal EnableExtensions
title AutoHire - Startup Console
cd /d "%~dp0.."
set "ROOT=%CD%"
set "PORT=8000"
if not "%~1"=="" set "PORT=%~1"
echo.
echo ============================================================
echo   AutoHire startup
echo   Project: %ROOT%
echo   Port:    %PORT%
echo ============================================================
echo.

REM Find Python without relying on PATH command quoting.
set "PYEXE="
where py.exe >nul 2>&1
if not errorlevel 1 (
  py -3 --version
  if not errorlevel 1 set "PYEXE=py"
)
if not defined PYEXE (
  where python.exe >nul 2>&1
  if not errorlevel 1 (
    python --version
    if not errorlevel 1 set "PYEXE=python"
  )
)
if not defined PYEXE (
  echo [ERROR] Python 3 was not found.
  echo Install Python 3.10 or newer, enable "Add python.exe to PATH", then run start.bat again.
  goto :failed
)

set "VENV=%ROOT%\.venv"
set "VPY=%VENV%\Scripts\python.exe"
if not exist "%VPY%" (
  echo [1/4] Creating private Python environment...
  if /i "%PYEXE%"=="py" (
    py -3 -m venv "%VENV%"
  ) else (
    python -m venv "%VENV%"
  )
  if errorlevel 1 (
    echo [ERROR] Could not create .venv.
    goto :failed
  )
)

echo [2/4] Checking pip...
"%VPY%" -m ensurepip --upgrade
if errorlevel 1 (
  echo [ERROR] Python pip bootstrap failed.
  goto :failed
)

echo [3/4] Installing/verifying AutoHire dependencies...
"%VPY%" -m pip install --disable-pip-version-check -r "%ROOT%\requirements.txt"
if errorlevel 1 (
  echo [ERROR] Dependency installation failed. Check internet access and see the error above.
  goto :failed
)

echo [4/4] Checking Playwright Chromium...
"%VPY%" -c "from playwright.sync_api import sync_playwright; print('Playwright Python package: OK')"
if errorlevel 1 (
  echo [ERROR] Playwright is not importable in AutoHire's private environment.
  goto :failed
)
"%VPY%" -m playwright install chromium
if errorlevel 1 (
  echo [ERROR] Chromium installation failed. Portal browser sessions cannot start.
  goto :failed
)

echo.
echo Starting AutoHire server. Keep this window open.
echo Browser: http://localhost:%PORT%/AutoHire.html
echo Stop AutoHire with Ctrl+C in this window.
echo.
"%VPY%" "%ROOT%\scripts\server.py" "%PORT%"
echo.
echo AutoHire server has stopped.
goto :end

:failed
echo.
echo AutoHire could not start. The error is shown above.
echo Copy this console text if you need support.
:end
echo.
pause
