@echo off
echo This will clean the git history to remove large files...
echo.

echo Removing fish_env from history...
git filter-branch --force --index-filter "git rm -rf --cached --ignore-unmatch fish_env/" --prune-empty --tag-name-filter cat -- --all

echo.
echo Removing model files from history...
git filter-branch --force --index-filter "git rm -f --cached --ignore-unmatch fish_classifier_project/models/*.pt fish_classifier_project/models/*.pth fish_classifier_project/models/*.ts fish_classifier_project/models/model.ts" --prune-empty --tag-name-filter cat -- --all

echo.
echo Cleaning up...
git reflog expire --expire=now --all
git gc --prune=now --aggressive

echo.
echo Force pushing to GitHub...
git push -u origin main --force

echo.
echo Done!
pause
