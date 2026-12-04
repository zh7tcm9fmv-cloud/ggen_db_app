@echo off
cd /d "%~dp0\.."
REM Desktop audit + Live Track. Pass args through, e.g. Load_Perf.bat --live-track
REM Prefer 3.14 (GGen App Update); fall back to py -3.
py -3.14 scripts\load_perf_dashboard_app.py %*
if errorlevel 1 py -3 scripts\load_perf_dashboard_app.py %*
if errorlevel 1 pause
