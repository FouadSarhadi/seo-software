@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" ".venv\Scripts\python.exe" -c "import publicsuffixlist" 2>nul
if errorlevel 1 goto sync
if exist ".venv\Scripts\python.exe" goto ready
:sync
(
  uv sync --extra google
  if errorlevel 1 goto failed
)
:ready
set "PYTHONPATH=%CD%\src"
if /I "%~1"=="--check" (
  ".venv\Scripts\python.exe" -c "import seo_analysis.ui.studio, google_auth_oauthlib, keyring"
  if errorlevel 1 exit /b 1
  exit /b 0
)
if /I "%~1"=="--practice" (
  ".venv\Scripts\python.exe" -m seo_analysis.ui.studio --practice
  if errorlevel 1 goto failed
  exit /b 0
)
echo Open http://127.0.0.1:8766/ in your browser. Press Ctrl+C to stop.
".venv\Scripts\python.exe" -m seo_analysis.ui.studio
if not errorlevel 1 exit /b 0
:failed
echo Check the error above. A fresh checkout requires uv and Python 3.12.
pause
exit /b 1
