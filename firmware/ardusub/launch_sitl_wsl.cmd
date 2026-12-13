@echo off
setlocal
for %%I in ("%~dp0..\..") do set "SQUID_ROOT=%%~fI"
cd /d "%SQUID_ROOT%"

set "PY_EXE=%SQUID_PYTHON%"
if not defined PY_EXE if exist "%SQUID_ROOT%\..\VeriMent\.venv\Scripts\python.exe" set "PY_EXE=%SQUID_ROOT%\..\VeriMent\.venv\Scripts\python.exe"
if not defined PY_EXE if exist "%SQUID_ROOT%\..\Environment\.venv\Scripts\python.exe" set "PY_EXE=%SQUID_ROOT%\..\Environment\.venv\Scripts\python.exe"
if not defined PY_EXE if exist "%SQUID_ROOT%\.venv\Scripts\python.exe" set "PY_EXE=%SQUID_ROOT%\.venv\Scripts\python.exe"
if not defined PY_EXE set "PY_EXE=python"

"%PY_EXE%" -u "%SQUID_ROOT%\sim\squid_pilot.py" --sitl --launch-wsl --port 8766 --ardupilot-udp 9002 --mavlink udp:0.0.0.0:14550 %*
