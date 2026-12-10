@echo off
cd /d "%~dp0"
if not exist "data\default of credit card clients.xls" (echo Missing original UCI XLS. Follow README.md. & pause & exit /b 1)
if not exist .venv\Scripts\python.exe (echo Run setup_windows.bat first. & pause & exit /b 1)
.venv\Scripts\python.exe pd_pipeline.py --mode uci --input "data\default of credit card clients.xls" --output output_uci
pause
