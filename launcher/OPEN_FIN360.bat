@echo off
setlocal
cd /d "%~dp0"
set "PY=%~dp0..\FIN360_AI_Stage12\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%~dp0..\FIN360_Module2_Final\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" "%~dp0launcher.py" %*
if errorlevel 1 pause
endlocal
