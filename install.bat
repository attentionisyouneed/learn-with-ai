@echo off
setlocal enabledelayedexpansion

echo ==============================================
echo   learn-with-ai Universal Installer (Windows)
echo ==============================================
echo.

set "SRC=%~dp0"
if not exist "%SRC%SKILL.md" (
    echo [ERROR] SKILL.md not found. Please extract the zip fully first.
    pause
    exit /b 1
)

:: 1. Setup shared venv for floating tutor if Python exists
set "VENV_PY=%SRC%.venv\Scripts\python.exe"
set "VENV_PYW=%SRC%.venv\Scripts\pythonw.exe"
if not exist "%VENV_PY%" (
    where python >nul 2>nul
    if not errorlevel 1 (
        echo [INFO] Creating Python venv and installing pywebview + httpx...
        python -m venv "%SRC%.venv"
        "%VENV_PY%" -m pip install --disable-pip-version-check --timeout 15 --retries 2 -r "%SRC%requirements.txt" -q -i https://pypi.tuna.tsinghua.edu.cn/simple
        if errorlevel 1 (
            echo [INFO] Tsinghua mirror failed, retrying with default PyPI...
            "%VENV_PY%" -m pip install --disable-pip-version-check --timeout 15 --retries 2 -r "%SRC%requirements.txt" -q
        )
    ) else (
        echo [WARN] Python not found in PATH. Please install Python 3.10+ then run: pip install -r requirements.txt
    )
)

:: 2. Write shared env.json so every Agent Harness finds the exact venv
if exist "%VENV_PY%" (
    set "CFG_DIR=%APPDATA%\LearnWithAI"
    if not exist "!CFG_DIR!" mkdir "!CFG_DIR!" >nul 2>&1
    set "LWA_SRC=%SRC%"
    "%VENV_PY%" -c "import json, pathlib, os; src=os.environ['LWA_SRC'].rstrip('\\/'); d=pathlib.Path(os.environ['APPDATA'])/'LearnWithAI'; d.mkdir(parents=True, exist_ok=True); v=pathlib.Path(src)/'.venv'/'Scripts'; (d/'env.json').write_text(json.dumps({'venv_python': str(v/'python.exe'), 'venv_pythonw': str(v/'pythonw.exe'), 'source_dir': src}, ensure_ascii=False, indent=2), encoding='utf-8')"
    echo [OK] env.json written to "!CFG_DIR!\env.json"
)

set "INSTALLED=0"

:: 3. Universal & Antigravity default targets
call :INSTALL_SKILL "Antigravity" "%USERPROFILE%\.gemini\config\skills\learn-with-ai"
set /a INSTALLED+=1 >nul
call :INSTALL_SKILL "Universal" "%USERPROFILE%\.agents\skills\learn-with-ai"
set /a INSTALLED+=1 >nul

:: 4. Optional installed Agent Harnesses (single-line IF avoids nested CALL block quirks)
if exist "%USERPROFILE%\.dsh" call :INSTALL_OPT "dsh" "%USERPROFILE%\.dsh\skills\learn-with-ai"
if exist "%USERPROFILE%\.cursor" call :INSTALL_OPT "Cursor" "%USERPROFILE%\.cursor\skills\learn-with-ai"
if exist "%USERPROFILE%\.claude" call :INSTALL_OPT "Claude Code" "%USERPROFILE%\.claude\skills\learn-with-ai"
if exist "%USERPROFILE%\.codex" call :INSTALL_OPT "Codex" "%USERPROFILE%\.codex\skills\learn-with-ai"
if exist "%USERPROFILE%\.workbuddy" call :INSTALL_OPT "WorkBuddy" "%USERPROFILE%\.workbuddy\skills\learn-with-ai"
if exist "%USERPROFILE%\.workbuddy-ai" call :INSTALL_OPT "WorkBuddy AI" "%USERPROFILE%\.workbuddy-ai\skills\learn-with-ai"

:: 5. Slash-command shims for CLI harnesses that separate /commands from skills
if exist "%USERPROFILE%\.config\opencode" call :WRITE_OPENCODE_SHIM
if exist "%USERPROFILE%\.codex" call :WRITE_CODEX_SHIM
if exist "%USERPROFILE%\.gemini\settings.json" call :WRITE_GEMINI_SHIM

echo.
echo ----------------------------------------------
echo Installed to %INSTALLED% Agent Harness directory(s).
echo Note:
echo   - Restart or open a new chat in each Agent to refresh /learn-with-ai
echo   - Click the top-right button to fill in your own OpenAI-compatible API
echo ----------------------------------------------
echo.
pause
exit /b 0

:INSTALL_OPT
call :INSTALL_SKILL %1 %2
set /a INSTALLED+=1 >nul
exit /b 0

:WRITE_OPENCODE_SHIM
if not exist "%USERPROFILE%\.config\opencode\commands" mkdir "%USERPROFILE%\.config\opencode\commands" >nul 2>&1
> "%USERPROFILE%\.config\opencode\commands\learn-with-ai.md" (
    echo ---
    echo description: Open learn-with-ai floating tutor for step-by-step learning
    echo ---
    echo Load and strictly follow `%USERPROFILE%\.agents\skills\learn-with-ai\SKILL.md`.
    echo Apply it to the user's request: $ARGUMENTS
)
echo [OK] OpenCode /learn-with-ai command shim
exit /b 0

:WRITE_CODEX_SHIM
if not exist "%USERPROFILE%\.codex\prompts" mkdir "%USERPROFILE%\.codex\prompts" >nul 2>&1
> "%USERPROFILE%\.codex\prompts\learn-with-ai.md" (
    echo ---
    echo description: Open learn-with-ai floating tutor for step-by-step learning
    echo ---
    echo Load and strictly follow `%USERPROFILE%\.agents\skills\learn-with-ai\SKILL.md`.
    echo Apply it to the user's request: $ARGUMENTS
)
echo [OK] Codex prompt shim
exit /b 0

:WRITE_GEMINI_SHIM
if not exist "%USERPROFILE%\.gemini\commands" mkdir "%USERPROFILE%\.gemini\commands" >nul 2>&1
> "%USERPROFILE%\.gemini\commands\learn-with-ai.toml" (
    echo description = "Open learn-with-ai floating tutor for step-by-step learning"
    echo prompt = "Load and strictly follow ~/.gemini/config/skills/learn-with-ai/SKILL.md. Apply it to: {{args}}"
)
echo [OK] Gemini CLI /learn-with-ai command shim
exit /b 0

:INSTALL_SKILL
set "TOOL_NAME=%~1"
set "TARGET=%~2"
if not exist "%TARGET%\references" mkdir "%TARGET%\references" >nul 2>&1
if not exist "%TARGET%\scripts\ui" mkdir "%TARGET%\scripts\ui" >nul 2>&1
copy /Y "%SRC%SKILL.md" "%TARGET%\SKILL.md" >nul
copy /Y "%SRC%requirements.txt" "%TARGET%\requirements.txt" >nul
copy /Y "%SRC%README.md" "%TARGET%\README.md" >nul
if exist "%SRC%LICENSE" copy /Y "%SRC%LICENSE" "%TARGET%\LICENSE" >nul
for %%F in ("%SRC%*.vbs") do copy /Y "%%F" "%TARGET%\" >nul
for %%F in ("%SRC%*.bat") do if /i not "%%~nxF"=="install.bat" copy /Y "%%F" "%TARGET%\" >nul
copy /Y "%SRC%references\*" "%TARGET%\references\" >nul
copy /Y "%SRC%scripts\*.py" "%TARGET%\scripts\" >nul
copy /Y "%SRC%scripts\ui\*.html" "%TARGET%\scripts\ui\" >nul
if errorlevel 1 (
    echo [FAIL] !TOOL_NAME! : !TARGET!
) else (
    echo [OK] !TOOL_NAME! : !TARGET!
)
exit /b 0
