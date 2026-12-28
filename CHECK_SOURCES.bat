@echo off
setlocal
cd /d "%~dp0"
echo AutoHire - read-only source health check
echo This checks public ATS and aggregator endpoints from this PC.
echo It does not log into or scrape job portals.
echo.
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" "scripts\source_health_check.py"
) else (
  py -3 "scripts\source_health_check.py"
)
echo.
pause
