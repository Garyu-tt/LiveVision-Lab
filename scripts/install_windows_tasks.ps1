param([string]$Python = (Get-Command python.exe).Source, [int]$Port = 8765)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$state = Join-Path $root 'state\livevision.sqlite3'
$entry = Join-Path $PSScriptRoot 'service_entry.py'
$pythonw = Join-Path (Split-Path $Python -Parent) 'pythonw.exe'
if (!(Test-Path $pythonw)) { throw 'pythonw.exe not found' }
foreach ($role in @('worker','dashboard')) {
    if (Get-ScheduledTask -TaskName ('LiveVisionLab-' + $role) -ErrorAction SilentlyContinue) {
        throw 'LiveVision task already exists; inspect before updating.'
    }
}
$listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,$Port)
try { $listener.Start() } finally { $listener.Stop() }
Push-Location $root
try { & $Python -m livevision --state $state init } finally { Pop-Location }
if ($LASTEXITCODE -ne 0) { throw 'State initialization failed' }
$identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $identity
$settings = New-ScheduledTaskSettingsSet -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero) -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -Priority 7
foreach ($role in @('worker','dashboard')) {
    $name = 'LiveVisionLab-' + $role
    $arguments = '"' + $entry + '" ' + $role + ' --state "' + $state + '" --port ' + $Port
    $action = New-ScheduledTaskAction -Execute $pythonw -Argument $arguments -WorkingDirectory $root
    Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description 'Local authorized LiveVision research; no external model API' | Out-Null
    Start-ScheduledTask -TaskName $name
}
Get-ScheduledTask -TaskName 'LiveVisionLab-*' | Select-Object TaskName,State
