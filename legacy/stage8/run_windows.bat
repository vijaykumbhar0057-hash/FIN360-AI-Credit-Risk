@echo off
cd /d "%~dp0"
py -3.12 -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
.venv\Scripts\python.exe ml_credit.py --mode synthetic --output output_rerun
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m unittest -v test_ml
if errorlevel 1 goto fail
.venv\Scripts\python.exe verify_export.py
if errorlevel 1 goto fail
echo Completed synthetic laboratory. Open the supplied workbook.
pause
exit /b 0
:fail
echo Failed. Read the error above. Install Python 3.12 if needed.
pause
exit /b 1
