# Publishes the pipeline's new output: commits ONLY exports/ and reports/ and pushes them
# to GitHub. Render (API) then redeploys by itself and the website shows the new data.
# Called by run_pipeline.ps1 after a successful run. Run by hand: .\scripts\publish.ps1
#
# Safe by design:
# - only the folders exports/ and reports/ are committed, nothing else (never data/ or .env)
# - only on the branch main, and only if something really changed (not just the date)
# - never asks for a password (fails and logs instead), never forces a push
param([string]$Branch = "main")
$ErrorActionPreference = "Continue"
Set-Location (Join-Path $PSScriptRoot "..")
New-Item -ItemType Directory -Force -Path "logs" | Out-Null
$log = Join-Path "logs" "publish.log"
function Write-Log([string]$text) {
    $line = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') $text"
    Write-Host $line
    Add-Content -Path $log -Value $line -Encoding UTF8
}
$env:GIT_TERMINAL_PROMPT = "0"   # no password prompts in a scheduled task
$paths = @("exports", "reports")

$current = (git rev-parse --abbrev-ref HEAD).Trim()
if ($current -ne $Branch) { Write-Log "Skipped: on branch '$current', not '$Branch'."; exit 0 }

git add -- $paths
# Ignore lines that only change on every run (the date the files were written).
# Not --quiet: with it git skips the -I rule. No double quotes in the pattern:
# Windows PowerShell 5.1 passes them to git wrongly.
git diff --cached --exit-code -I 'generated_on|made_on' -- $paths | Out-Null
if ($LASTEXITCODE -eq 0) {
    git reset -q -- $paths   # unstage again, nothing worth publishing
    $message = "Nothing new to publish."
} else {
    $changed = (git diff --cached --name-only -- $paths | Measure-Object -Line).Lines
    git commit -q -m "Matchday update $(Get-Date -Format 'yyyy-MM-dd')" -- $paths
    if ($LASTEXITCODE -ne 0) { Write-Log "FAILED: git commit (exit $LASTEXITCODE)."; exit 1 }
    $message = "Published $changed changed files: $(git log -1 --format='%h %s')"
}
# Push whatever GitHub does not have yet, also an update whose push failed last time
git fetch -q origin $Branch
$ahead = [int](git rev-list --count "origin/$Branch..$Branch")
if ($ahead -eq 0) { Write-Log $message; exit 0 }
git push -q origin $Branch
if ($LASTEXITCODE -ne 0) {
    Write-Log "FAILED: git push (exit $LASTEXITCODE). The commit is saved locally; it goes out with the next successful push."
    exit 1
}
Write-Log "$message (pushed $ahead commit(s))"
exit 0
