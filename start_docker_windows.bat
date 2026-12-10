@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -File "%~dp0start_docker_windows.ps1"
if errorlevel 1 (
  echo.
  echo If PowerShell blocked this downloaded script, use the local Codex instructions in CODEX_LOCAL_TASK.md.
  pause
  exit /b 1
)
echo.
echo QuestLab is running in Docker. Closing this window does not stop the containers.
pause
endlocal
