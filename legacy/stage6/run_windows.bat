@echo off
cd /d "%~dp0"
py -3 basel.py --output output || goto fail
py -3 -m unittest -v test_basel || goto fail
echo Stage 6 calculations and tests complete.
pause
exit /b 0
:fail
echo Review the error above.
pause
exit /b 1
