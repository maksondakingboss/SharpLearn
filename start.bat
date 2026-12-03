@echo off
chcp 65001 >nul
cd /d "%~dp0"
where dotnet >nul 2>nul
if errorlevel 1 (
  echo .NET SDK not found. Install .NET 10 SDK: https://dotnet.microsoft.com/download
  pause
  exit /b 1
)
echo Starting SharpLearn... First start downloads packages and builds, it takes about a minute.
dotnet run -c Release
pause
