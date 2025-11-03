@echo off
echo Checking what files git is tracking...
echo.
git ls-files | findstr /i "sqlite db media models"
echo.
echo.
echo Checking sizes of tracked files...
git ls-files -z | xargs -0 du -h | sort -h | tail -20
pause
