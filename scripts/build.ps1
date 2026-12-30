$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Python = Join-Path $Root '.venv\Scripts\python.exe'
if (!(Test-Path $Python)) { throw 'Run scripts\install.ps1 first.' }
& $Python -m pip install '.[build]'
if ($LASTEXITCODE -ne 0) { throw 'Build dependencies failed' }
& $Python -m PyInstaller --noconfirm --clean --onedir --windowed --name Klipwel --paths src src/quickvault/__main__.py
if ($LASTEXITCODE -ne 0) { throw 'Packaging failed' }
Write-Host 'Run dist\Klipwel\Klipwel.exe'
