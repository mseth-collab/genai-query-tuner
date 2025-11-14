@echo off
echo ========================================
echo  GitHub Setup for GenAI SQL Query Tuner
echo ========================================
echo.

cd /d C:\Users\mseth\Documents\genai-query-tuner

echo Step 1: Initializing Git repository...
git init
echo.

echo Step 2: Adding all files...
git add .
echo.

echo Step 3: Checking status...
git status
echo.

echo Step 4: Committing files...
git commit -m "Initial commit: GenAI SQL Query Tuner with GPT-4 optimization"
echo.

echo ========================================
echo  MANUAL STEPS REQUIRED:
echo ========================================
echo.
echo 1. Create a new repository on GitHub:
echo    - Go to: https://github.com/new
echo    - Name: genai-query-tuner
echo    - Make it public
echo    - Don't initialize with README
echo.
echo 2. Connect to YOUR GitHub repo:
echo    git remote add origin https://github.com/mseth-collab/genai-query-tuner.git
echo.
echo 3. Push to GitHub:
echo    git push -u origin main
echo.
echo 4. If branch error, run:
echo    git branch -M main
echo    git push -u origin main
echo.

pause