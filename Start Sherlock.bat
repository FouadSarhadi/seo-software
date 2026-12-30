@echo off
setlocal
title Sherlock
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" ".venv\Scripts\python.exe" -c "import publicsuffixlist, google_auth_oauthlib, keyring, playwright" 2>nul
if errorlevel 1 goto sync
if exist ".venv\Scripts\python.exe" goto ready
:sync
(
  uv sync --locked --inexact --extra google --extra browser
  if errorlevel 1 goto failed
)
:ready
set "PYTHONPATH=%CD%\src"
if /I "%~1"=="--check" (
  ".venv\Scripts\python.exe" -c "import seo_analysis.ui.studio, google_auth_oauthlib, keyring, playwright"
  if errorlevel 1 exit /b 1
  exit /b 0
)
if /I "%~1"=="--practice" (
  title Sherlock Practice
  ".venv\Scripts\python.exe" -m seo_analysis.ui.studio --practice
  if errorlevel 1 goto failed
  exit /b 0
)
echo Sherlock is starting. Open http://127.0.0.1:8766/ in your browser. Press Ctrl+C to stop.
".venv\Scripts\python.exe" -m seo_analysis.ui.studio
if not errorlevel 1 exit /b 0
:failed
echo Check the error above. A fresh checkout requires uv and Python 3.12.
pause
exit /b 1
