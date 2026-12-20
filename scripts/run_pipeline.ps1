# Runs the whole pipeline once, then publishes the new forecasts to the website
# (publish.ps1: commit + push of exports/ and reports/ only).
# Used by Windows Task Scheduler (see register_task.ps1).
# Run by hand:  .\scripts\run_pipeline.ps1   (-Force: rebuild everything, -NoPublish: no push)
param([switch]$Force, [switch]$NoPublish)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$arguments = @("-m", "src.pipeline.run")
if ($Force) { $arguments += "--force" }
# Python warnings go to stderr. Windows PowerShell 5.1 can treat stderr text as
# an error, so only the exit code decides whether the run failed.
$ErrorActionPreference = "Continue"
& ".\.venv\Scripts\python.exe" @arguments
$code = $LASTEXITCODE
if ($code -ne 0) { exit $code }   # a failed run is never published
if (-not $NoPublish) { & (Join-Path $PSScriptRoot "publish.ps1"); exit $LASTEXITCODE }
exit 0
