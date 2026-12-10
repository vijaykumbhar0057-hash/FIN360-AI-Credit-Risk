@echo off
cd /d "%~dp0"
py -3 -m unittest -v test_lending
if errorlevel 1 exit /b 1
set /p dest=Enter a new output folder name (e.g. output_run2): 
py -3 lending.py --output "%dest%"
pause
