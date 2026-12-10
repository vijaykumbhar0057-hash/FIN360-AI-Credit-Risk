@echo off
setlocal
cd /d "%~dp0"
set "PY=%~dp0..\FIN360_AI_Stage12\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%~dp0..\FIN360_Module2_Final\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" "%~dp0install_shortcut.py"
if errorlevel 1 (
 echo Shortcut creation failed. You can still double-click OPEN_FIN360.bat.
 pause
 exit /b 1
)
echo.
echo Installation complete. Double-click FIN360 AI on your Desktop.
echo No project files have been modified.
pause
endlocal
