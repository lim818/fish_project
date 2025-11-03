@echo off
echo Cleaning up old git repository...
rmdir /s /q .git

echo.
echo Initializing new git repository...
git init

echo.
echo Adding files (excluding large files per .gitignore)...
git add .

echo.
echo Creating initial commit...
git commit -m "Initial commit"

echo.
echo Setting branch to main...
git branch -M main

echo.
echo Adding GitHub remote...
git remote add origin https://github.com/lim818/fish_project.git

echo.
echo Pushing to GitHub...
git push -u origin main --force

echo.
echo Done! Check if push was successful.
pause
