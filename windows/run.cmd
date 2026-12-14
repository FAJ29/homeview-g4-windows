@echo off
rem Runs one HomeView service (server.py or relay.py) from the project folder with the project's Python.
rem Task Scheduler calls this; you can also run it by hand:  windows\run.cmd server.py
cd /d "%~dp0.."
set PYTHONUTF8=1
set PYTHONUNBUFFERED=1
if not exist logs mkdir logs
".venv\Scripts\python.exe" %1 >> "logs\%~n1.log" 2>&1
