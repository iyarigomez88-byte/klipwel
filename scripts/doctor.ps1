param([switch]$Deep,[switch]$Json,[switch]$Repair)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root '.venv\Scripts\python.exe'
if (!(Test-Path $Python)) { throw 'Run scripts\install.ps1 first.' }
$Flags = @()
if ($Deep) { $Flags += '--deep' }
if ($Json) { $Flags += '--json' }
if ($Repair) { $Flags += '--repair' }
& $Python -m quickvault doctor @Flags
exit $LASTEXITCODE
