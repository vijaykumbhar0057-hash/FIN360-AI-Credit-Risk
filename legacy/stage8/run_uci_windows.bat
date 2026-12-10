@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 echo Run run_windows.bat first.
 pause
 exit /b 1
)
if not exist data\SouthGermanCredit.asc (
 echo Download the original UCI file and place SouthGermanCredit.asc in data.
 pause
 exit /b 1
)
.venv\Scripts\python.exe ml_credit.py --mode uci --input data\SouthGermanCredit.asc --output output_uci
if errorlevel 1 exit /b 1
echo Genuine-data CSV outputs are in output_uci. Do not overwrite synthetic workbook.
pause
