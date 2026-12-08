@echo off
setlocal
set "SQUID_ROOT=%~dp0..\.."
set "PY_EXE=C:\Users\RYAN-PERSONAL\Engineering\Environment\.venv\Scripts\python.exe"

"%PY_EXE%" -u "%SQUID_ROOT%\sim\squid_pilot.py" --sitl --launch-wsl --port 8766 --ardupilot-udp 9002 --mavlink udp:0.0.0.0:14550 %*
