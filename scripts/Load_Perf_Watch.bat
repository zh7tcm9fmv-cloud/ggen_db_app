@echo off
REM Headless live pulse watchdog — tracks workers=2 cost/help + alerts.
REM Leaves scripts\load_perf_agent_wakeup.json on critical for away-agent handoff.
cd /d "%~dp0\.."
py -3 scripts\load_perf_watchdog.py %*
