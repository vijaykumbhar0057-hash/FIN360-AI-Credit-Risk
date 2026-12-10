@echo off
cd /d "%~dp0"
py -3 ecl.py --output output || goto fail
py -3 -m unittest -v test_ecl || goto fail
echo Stage 5 illustrative ECL run complete.
pause
exit /b 0
:fail
echo Check the error above and README.md.
pause
exit /b 1
