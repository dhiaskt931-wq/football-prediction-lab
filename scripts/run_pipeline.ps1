# Runs the whole pipeline once. Used by Windows Task Scheduler (see register_task.ps1).
# Run by hand:  .\scripts\run_pipeline.ps1   (add -Force to rebuild everything)
param([switch]$Force)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$arguments = @("-m", "src.pipeline.run")
if ($Force) { $arguments += "--force" }
# Python warnings go to stderr. Windows PowerShell 5.1 can treat stderr text as
# an error, so only the exit code decides whether the run failed.
$ErrorActionPreference = "Continue"
& ".\.venv\Scripts\python.exe" @arguments
exit $LASTEXITCODE
