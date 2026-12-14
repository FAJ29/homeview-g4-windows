# Installs the HomeView server and relay as Task Scheduler tasks that start when Windows starts (no log-in needed)
# and restart if they stop. Run in PowerShell as Administrator, from the project folder:
#   powershell -ExecutionPolicy Bypass -File windows\install-tasks.ps1
# Remove them again with:  powershell -ExecutionPolicy Bypass -File windows\install-tasks.ps1 -Remove
param([switch]$Remove)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$user = "$env:USERDOMAIN\$env:USERNAME"
foreach ($svc in 'server', 'relay') {
    $name = "HomeView $svc"
    Unregister-ScheduledTask -TaskName $name -Confirm:$false -ErrorAction SilentlyContinue
    if ($Remove) { Write-Host "Removed $name"; continue }
    $action = New-ScheduledTaskAction -Execute "$root\windows\run.cmd" -Argument "$svc.py" -WorkingDirectory $root
    $trigger = New-ScheduledTaskTrigger -AtStartup
    $trigger.Delay = 'PT30S'
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
        -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit (New-TimeSpan -Seconds 0)
    $principal = New-ScheduledTaskPrincipal -UserId $user -LogonType S4U -RunLevel Limited
    Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Principal $principal | Out-Null
    Start-ScheduledTask -TaskName $name
    Write-Host "Installed and started $name"
}
