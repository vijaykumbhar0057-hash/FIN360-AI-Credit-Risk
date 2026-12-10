@echo off
cd /d "%~dp0"
py -3 monitor.py --output output
if errorlevel 1 exit /b 1
py -3 -m unittest -v test_monitor
pause
