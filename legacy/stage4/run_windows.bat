@echo off
cd /d "%~dp0"
py -3 lgd_ead.py --workouts data\synthetic_workouts.csv --output output || goto fail
py -3 -m unittest -v test_model || goto fail
echo Scenario calculation and tests complete. Open the Stage 4 workbook.
pause
exit /b 0
:fail
echo Failed. Check the error above and README.md.
pause
exit /b 1
