@echo off
rem Forward existing shortcuts without changing the working directory.
call "%~dp0Start Sherlock.bat" %*
exit /b %errorlevel%
