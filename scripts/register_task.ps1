# Registers a Windows scheduled task that runs the pipeline every day at 08:00
# and publishes the new forecasts to the website (see run_pipeline.ps1).
# Run it ONCE yourself in PowerShell:  .\scripts\register_task.ps1
# Remove it again:  Unregister-ScheduledTask -TaskName "football-prediction-lab" -Confirm:$false
#
# Why daily: football-data.co.uk updates a few times a week. The pipeline itself
# downloads at most every 12 hours and skips the slow steps without new results.
param([string]$At = "08:00")
$ErrorActionPreference = "Stop"
$script = Join-Path $PSScriptRoot "run_pipeline.ps1"
$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$script`""
$trigger = New-ScheduledTaskTrigger -Daily -At $At
# StartWhenAvailable: if the PC was off at 08:00, run as soon as it is on again
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName "football-prediction-lab" -Action $action -Trigger $trigger `
    -Settings $settings -Description "Bundesliga forecasts: update data, ratings, forecasts, accuracy, publish to the website" -Force
Write-Host "Registered. Check it in Task Scheduler (taskschd.msc) or with: Get-ScheduledTask football-prediction-lab"
