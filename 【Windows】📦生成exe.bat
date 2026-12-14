@echo off
rem Jobs Russian Trainer: build a standalone EXE in project dist.
rem Missing dependencies are installed into the project .venv only.
setlocal DisableDelayedExpansion
echo Jobs Russian Trainer - Windows EXE builder
echo Creates project .venv / build / dist. Installs missing dependencies online.
echo Log: %%TEMP%%\JobsRussianTrainer-build.log
echo Output: dist\YYYY.MM.DD HH-mm-ss\ using local build time, shared by all artifacts.
echo Build clears old dist. On success, reveal output and launch the packaged app.
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -Command "if ([Console]::IsInputRedirected) { exit 1 }; [Console]::Write('Press Enter to continue, or Ctrl+C to cancel. '); $answer = [Console]::ReadLine(); if ($null -eq $answer -or $answer.Length -ne 0) { exit 1 }; exit 0"
if errorlevel 1 exit /b 1
where py >nul 2>nul
if errorlevel 1 goto use_python
py -3 -c "import sys, venv; assert sys.version_info.major == 3 and 11 <= sys.version_info.minor < 15" >nul 2>nul
if errorlevel 1 goto use_python
py -3 "%~dp0JobsRussianTrainer\scripts\manage.py" build --yes
goto done
:use_python
python -c "import sys, venv; assert sys.version_info.major == 3 and 11 <= sys.version_info.minor < 15" >nul 2>nul
if errorlevel 1 goto missing
python "%~dp0JobsRussianTrainer\scripts\manage.py" build --yes
goto done
:missing
echo Python 3.11-3.14 is required. Install from python.org and enable PATH.
pause
exit /b 1
:done
set "BUILD_RESULT=%ERRORLEVEL%"
if not "%BUILD_RESULT%"=="0" echo Build failed. Read the log in TEMP.
if "%BUILD_RESULT%"=="0" echo Build complete. Open the dist folder.
exit /b %BUILD_RESULT%
