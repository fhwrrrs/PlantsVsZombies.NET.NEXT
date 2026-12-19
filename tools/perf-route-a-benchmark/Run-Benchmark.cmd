@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
".\game\Lawn.exe" %*
set "pvz_rc=%ERRORLEVEL%"
echo.
if "%pvz_rc%"=="0" (echo Benchmark finished. See the Results path above.) else (echo Benchmark failed. See output above. An x64 .NET 10 Runtime may be needed.)
pause
exit /b %pvz_rc%
