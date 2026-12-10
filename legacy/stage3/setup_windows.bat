@echo off
cd /d "%~dp0"
py -3.11 -m venv .venv || goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
.venv\Scripts\python.exe pd_pipeline.py --mode synthetic --output output || goto fail
.venv\Scripts\python.exe -m unittest test_pipeline -v || goto fail
echo Synthetic software tests passed. Download original UCI data before real run.
pause
exit /b 0
:fail
echo Setup failed. Review above output and README.md.
pause
exit /b 1
