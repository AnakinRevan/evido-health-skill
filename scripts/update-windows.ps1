# Aktualizace aplikace Evido na Windows (PowerShell).
# Stáhne novou verzi z větve antigravity; na složku personal-data\ nikdy nesahá.

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $RepoRoot

if (-not (Test-Path (Join-Path $RepoRoot ".git"))) {
    Write-Host "Tato složka není git repozitář." -ForegroundColor Red
    exit 1
}

Write-Host "Stahuji aktualizace z větve antigravity ..."
git pull --ff-only origin antigravity
if ($LASTEXITCODE -ne 0) {
    Write-Host "Aktualizace selhala. Zkontrolujte připojení nebo lokální změny v repozitáři." -ForegroundColor Red
    exit 1
}

& (Join-Path $PSScriptRoot "install-windows.ps1")
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "Evido je aktualizované. Vaše složka personal-data zůstala nedotčená." -ForegroundColor Green
