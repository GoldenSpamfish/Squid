@echo off
title Project Squid — Real BlueOS 1.4.7 + Fathom-X Tether + ArduSub 4.7 SITL
cd /d C:\Users\RYAN-PERSONAL\Engineering\Squid

echo ============================================================================
echo   Project Squid — Full Emulated Companion Stack (BlueOS + Fathom-X + SITL)
echo ============================================================================
echo   1. Squid 3D Lake Sim   : http://127.0.0.1:8766/
echo   2. Real BlueOS 1.4.7   : http://127.0.0.1/ (and WSL eth0 IP printed below)
echo   3. BlueRobotics Cockpit: URL printed below (click "Cockpit GCS" in 3D UI!)
echo ============================================================================
echo.

C:\Users\RYAN-PERSONAL\Engineering\Environment\.venv\Scripts\python.exe sim\squid_pilot.py --sitl --launch-wsl --blueos %*

if errorlevel 1 (
    echo.
    echo [ERROR] Stack exited with code %errorlevel%.
    pause
)
