@echo off
rem Jobs Russian Trainer: build a standalone EXE in project dist.
rem Missing dependencies are installed into the project .venv only.
setlocal DisableDelayedExpansion
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -Command "$s=@{}; if (-not [Console]::IsOutputRedirected -and -not (Test-Path Env:NO_COLOR) -and $env:TERM -ne 'dumb' -and $env:PLAIN_OUTPUT -ne '1') { $s.ForegroundColor='Green' }; Write-Host @s 'Jobs Russian Trainer · Windows 打包。仅在项目内准备 Python 依赖。打包会清理旧 dist，完成后打开产物目录并启动应用。日志在 %%TEMP%%\JobsRussianTrainer-build.log。'; if ([Console]::IsInputRedirected) { exit 1 }; do { [Console]::Write('按回车继续，Ctrl+C 取消。'); $answer=[Console]::ReadLine(); if ($null -eq $answer) { exit 1 } } until ($answer.Length -eq 0); exit 0"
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
