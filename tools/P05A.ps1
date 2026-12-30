# Windows PowerShell 5.1, interactive owner session only. See research/P05A-results.md.
# SPDX-License-Identifier: GPL-3.0-only
[CmdletBinding()]
param([switch]$Mode4)
$ErrorActionPreference = 'Stop'
if (!$Mode4 -or ![Environment]::UserInteractive -or [Console]::IsInputRedirected -or
    [Console]::IsOutputRedirected -or $Host.Name -ne 'ConsoleHost') {
    throw 'STOP. Use the interactive owner procedure in research/P05A-results.md.'
}

$apple = @(Get-CimInstance -ClassName Win32_PnPEntity -Filter "DeviceID LIKE 'USB%VID_05AC%'" |
    Where-Object { $_.Present -and $_.DeviceID.StartsWith('USB\VID_05AC', [StringComparison]::OrdinalIgnoreCase) })
$parent = @($apple | Where-Object DeviceID -Like 'USB\VID_05AC&PID_12A8\*')
$mux = @($apple | Where-Object DeviceID -Like 'USB\VID_05AC&PID_12A8&MI_01\*')
if ($parent.Count -ne 1 -or $parent[0].Service -ne 'usbccgp' -or
    $mux.Count -ne 1 -or $mux[0].Service -ne 'WinUSB' -or $mux[0].ConfigManagerErrorCode -ne 0) {
    throw 'BLOCKED. Expected one 05AC:12A8 composite device with a working WinUSB MI_01.'
}

Add-Type -LiteralPath @("$PSScriptRoot\..\src\Diagnostic\UsbSnapshot.cs", "$PSScriptRoot\P05A.cs")
[P05A]::Run($mux[0].DeviceID)
