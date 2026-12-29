@echo off
rem Forward existing shortcuts without changing the working directory.
call "%~dp0Start Sherlock Workbench.cmd" %*
exit /b %errorlevel%
