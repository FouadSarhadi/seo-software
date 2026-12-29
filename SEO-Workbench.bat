@echo off
rem Forward existing shortcuts without changing the working directory.
call "%~dp0Sherlock-Workbench.bat" %*
exit /b %errorlevel%
