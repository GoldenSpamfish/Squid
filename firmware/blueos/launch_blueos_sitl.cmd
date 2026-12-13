@echo off
setlocal
title Project Squid — Real BlueOS 1.4.7 + Fathom-X Tether + ArduSub 4.7 SITL
for %%I in ("%~dp0..\..") do set "SQUID_ROOT=%%~fI"
cd /d "%SQUID_ROOT%"

set "PY_EXE=%SQUID_PYTHON%"
if not defined PY_EXE if exist "%SQUID_ROOT%\..\VeriMent\.venv\Scripts\python.exe" set "PY_EXE=%SQUID_ROOT%\..\VeriMent\.venv\Scripts\python.exe"
if not defined PY_EXE if exist "%SQUID_ROOT%\..\Environment\.venv\Scripts\python.exe" set "PY_EXE=%SQUID_ROOT%\..\Environment\.venv\Scripts\python.exe"
if not defined PY_EXE if exist "%SQUID_ROOT%\.venv\Scripts\python.exe" set "PY_EXE=%SQUID_ROOT%\.venv\Scripts\python.exe"
if not defined PY_EXE set "PY_EXE=python"

echo ============================================================================
echo   Project Squid — Full Emulated Companion Stack (BlueOS + Fathom-X + SITL)
echo ============================================================================
echo   Project Root          : %SQUID_ROOT%
echo   Python                : %PY_EXE%
echo   1. Squid 3D Lake Sim  : http://127.0.0.1:8766/  (Orbit view + 1080p30 Nose FPV)
echo   2. Real BlueOS 1.4.7  : http://127.0.0.1/ (and WSL eth0 IP printed below)
echo   3. BlueRobotics Cockpit: URL printed below (click "Cockpit GCS" in 3D UI!)
echo ============================================================================
echo.

"%PY_EXE%" sim\squid_pilot.py --sitl --launch-wsl --blueos %*

if errorlevel 1 (
    echo.
    echo [ERROR] Stack exited with code %errorlevel%.
    pause
)
