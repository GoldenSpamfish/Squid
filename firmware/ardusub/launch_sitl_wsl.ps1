<#
.SYNOPSIS
  Launch Project Squid 3D WebGL2 Cockpit + managed WSL2 ArduSub SITL in one window.
.EXAMPLE
  .\firmware\ardusub\launch_sitl_wsl.ps1
  .\firmware\ardusub\launch_sitl_wsl.ps1 -Wipe
#>
param(
    [switch]$MavProxy,
    [switch]$Wipe,
    [int]$Port = 8766,
    [int]$UdpPort = 9002,
    [int]$MavPort = 14550
)

$ErrorActionPreference = "Stop"
$SquidRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$Candidates = @(
    $env:SQUID_PYTHON,
    (Join-Path $SquidRoot "..\VeriMent\.venv\Scripts\python.exe"),
    (Join-Path $SquidRoot "..\Environment\.venv\Scripts\python.exe"),
    (Join-Path $SquidRoot ".venv\Scripts\python.exe")
) | Where-Object { $_ -and (Test-Path $_) }
$PyExe = if ($Candidates) { $Candidates[0] } else { "python" }
$PilotScript = Join-Path $SquidRoot "sim\squid_pilot.py"

$ArgsList = @("-u", $PilotScript, "--sitl", "--launch-wsl", "--port", "$Port", "--ardupilot-udp", "$UdpPort", "--mavlink", "udp:0.0.0.0:$MavPort")
if ($Wipe) { $ArgsList += "--wipe" }
if ($MavProxy) { $ArgsList += "--mavproxy" }

& $PyExe @ArgsList
