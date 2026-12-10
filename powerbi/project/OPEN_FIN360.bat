@echo off
cd /d "%~dp0"
python check_and_open.py
if errorlevel 1 pause
