@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  uv sync --extra google
  if errorlevel 1 goto failed
)
set "PYTHONPATH=%CD%\src"
if /I "%~1"=="--check" (
  ".venv\Scripts\python.exe" -c "import seo_analysis.ui.studio, google_auth_oauthlib, keyring"
  if errorlevel 1 exit /b 1
  exit /b 0
)
echo Open http://127.0.0.1:8766/ in your browser. Press Ctrl+C to stop.
".venv\Scripts\python.exe" -m seo_analysis.ui.studio
if not errorlevel 1 exit /b 0
:failed
echo Check the error above. A fresh checkout requires uv and Python 3.12.
pause
exit /b 1
