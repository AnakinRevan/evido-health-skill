# Instalace prostředí pro Evido na Windows (PowerShell).
# Vytvoří .venv v kořeni repozitáře a nainstaluje knihovny z .claude\skills\evido\requirements.txt.

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $RepoRoot

function Get-WorkingPython {
    $candidates = @(
        @{ Cmd = "py"; Args = @("-3") },
        @{ Cmd = "python"; Args = @() },
        @{ Cmd = "python3"; Args = @() }
    )
    foreach ($c in $candidates) {
        $cmdInfo = Get-Command $c.Cmd -ErrorAction SilentlyContinue
        if (-not $cmdInfo) { continue }
        if ($cmdInfo.Source -like "*WindowsApps*") { continue }
        try {
            $verText = & $c.Cmd @($c.Args + @("-c", "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')")) 2>$null
            if ($LASTEXITCODE -ne 0 -or -not $verText) { continue }
            $parts = $verText.Trim().Split(".")
            $major = [int]$parts[0]
            $minor = [int]$parts[1]
            if ($major -gt 3 -or ($major -eq 3 -and $minor -ge 10)) {
                return $c
            }
        } catch {
            continue
        }
    }
    return $null
}

$py = Get-WorkingPython
if (-not $py) {
    Write-Host "Nenašel jsem funkční Python 3.10 nebo novější." -ForegroundColor Red
    Write-Host "Nainstalujte ho například příkazem: winget install -e --id Python.Python.3.12"
    Write-Host "Případně vypněte ve Windows nastavení: Aliasy pro spouštění aplikací pro python.exe."
    exit 1
}

$venvDir = Join-Path $RepoRoot ".venv"
$venvPython = Join-Path $venvDir "Scripts\python.exe"

if (-not (Test-Path $venvPython)) {
    Write-Host "Vytvářím virtuální prostředí .venv ..."
    & $py.Cmd @($py.Args + @("-m", "venv", $venvDir))
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Nepodařilo se vytvořit .venv." -ForegroundColor Red
        exit 1
    }
}

$env:PIP_USER = "0"
Write-Host "Aktualizuji pip a instaluji knihovny pro Evido ..."
& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { exit 1 }

$reqPath = Join-Path $RepoRoot ".claude\skills\evido\requirements.txt"
& $venvPython -m pip install -r $reqPath
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "Ověřuji knihovny ..."
& $venvPython -I -c "import pypdf, PIL, pillow_heif, numpy, pypdfium2; print('Knihovny OK')"
if ($LASTEXITCODE -ne 0) { exit 1 }

$profilPath = Join-Path $RepoRoot "personal-data\data\profil.json"
if (Test-Path $profilPath) {
    Write-Host "Kontroluji osobní data a přestavuji lokální web ..."
    & $venvPython -I -X utf8 .claude\skills\evido\tools\kontrola.py
    & $venvPython -I -X utf8 .claude\skills\evido\tools\web.py build
}

Write-Host "Instalace Evida je hotová." -ForegroundColor Green
Write-Host "V Antigravity otevřete tuto složku ($RepoRoot) a napište: začneme"
Write-Host "Později můžete Evido s webem i chatem spustit přímo poklepáním na: Evido.bat"
