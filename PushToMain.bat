@echo off
setlocal
cd /d "%~dp0"

echo ========================================
echo  Push to GitHub - origin/main
echo ========================================
echo.

git status -sb
echo.

set /p COMMIT_MSG="Commit message (press Enter to skip commit and push only): "
if not "%COMMIT_MSG%"=="" (
    echo.
    echo Staging all changes...
    git add -A
    git commit -m "%COMMIT_MSG%"
    if errorlevel 1 (
        echo.
        echo Commit failed. Nothing was pushed.
        pause
        exit /b 1
    )
    echo Commit OK.
    echo.
)

echo Pushing to https://github.com/Rosssaab/TikTokVideoMaker.git ...
git push -u origin main
if errorlevel 1 (
    echo.
    echo Push failed. Check git output above.
    pause
    exit /b 1
)

echo.
echo Push complete.
pause
