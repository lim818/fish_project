@echo off
echo Checking for large files in git...
git rev-list --objects --all | git cat-file --batch-check="%(objecttype) %(objectname) %(objectsize) %(rest)" | findstr blob | findstr /V "^blob [0-9a-f]* [0-9][0-9][0-9][0-9] " > large_files.txt

echo.
echo Removing model files from git tracking...
git rm --cached fish_classifier_project/models/*.pt
git rm --cached fish_classifier_project/models/*.pth
git rm --cached fish_classifier_project/models/*.ts
git rm --cached -r fish_env/

echo.
echo Committing changes...
git add .gitignore
git commit -m "Remove large files from tracking"

echo.
echo Pushing to GitHub...
git push -u origin main

echo.
echo Done! Check if push was successful.
pause
