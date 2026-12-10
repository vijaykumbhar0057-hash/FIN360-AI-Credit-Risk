@echo off
cd /d "%~dp0"
py -3.12 -m venv .venv || exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements.txt || exit /b 1
.venv\Scripts\python.exe -m unittest -v test_platform || exit /b 1
.venv\Scripts\python.exe run_sql.py || exit /b 1
echo Setup complete. Run launch_windows.bat for local Streamlit.
pause
