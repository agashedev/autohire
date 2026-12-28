@echo off
setlocal
cd /d "%~dp0"
title AutoHire v7.5.54 Full QA
echo ================================================
echo          AUTOHIRE v7.5.54 FULL QA - READ ONLY
echo ================================================
set "PY=%~dp0.venv\Scripts\python.exe"
if exist "%PY%" (
  "%PY%" scripts\full_autohire_qa.py
) else (
  where py >nul 2>nul
  if %errorlevel%==0 (
    py -3 scripts\full_autohire_qa.py
  ) else (
    python scripts\full_autohire_qa.py
  )
)
echo.
echo Reports created in: reports\
echo Open reports\FULL_QA_REPORT.html
echo.
pause
