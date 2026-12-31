@echo off
if exist "%~dp0.venv\Scripts\pythonw.exe" (
    start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0scripts\tutor_daemon.py"
    exit /b 0
)
if exist "%USERPROFILE%\.agents\skills\learn-with-ai\.venv\Scripts\pythonw.exe" (
    start "" "%USERPROFILE%\.agents\skills\learn-with-ai\.venv\Scripts\pythonw.exe" "%~dp0scripts\tutor_daemon.py"
    exit /b 0
)
where python >nul 2>nul
if not errorlevel 1 (
    python "%~dp0scripts\tutor_ctl.py" ensure-daemon
    if exist "%~dp0.venv\Scripts\pythonw.exe" start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0scripts\tutor_daemon.py"
    exit /b 0
)
echo [ERROR] Python not found. Please install Python 3.10+ and run install.bat first.
pause
