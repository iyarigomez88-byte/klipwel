param([switch]$AutoStart, [switch]$Launch)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
function Assert-Exit { if ($LASTEXITCODE -ne 0) { throw "Command failed: $LASTEXITCODE" } }
$Python = Join-Path $Root '.venv\Scripts\python.exe'
if (!(Test-Path $Python)) {
    if (Get-Command py -ErrorAction SilentlyContinue) { & py -3.12 -m venv .venv; Assert-Exit }
    elseif (Get-Command python -ErrorAction SilentlyContinue) { & python -m venv .venv; Assert-Exit }
    else { throw 'Install Python 3.12 (64-bit) first.' }
}
& $Python -c "import sys, struct; sys.exit(0 if sys.version_info >= (3,12) and struct.calcsize('P') == 8 else 1)"
Assert-Exit
# v0.1.0 used a different distribution name but the same Python package.
# Avoid two installers owning the same quickvault files in one environment.
& $Python -c "import importlib.metadata as m; import sys; sys.exit(int(any((d.metadata.get('Name') or '').lower() == 'klipwel' for d in m.distributions())))"
if ($LASTEXITCODE -ne 0) { throw 'Legacy Klipwel distribution detected. Use a new release directory and fresh .venv; keep the old vault intact.' }
& $Python -m pip install .
Assert-Exit
& $Python -m pip check
Assert-Exit
& $Python -m unittest discover -s tests -v
Assert-Exit
& $Python -m quickvault doctor --deep
Assert-Exit
if ($AutoStart) {
    $Startup = [Environment]::GetFolderPath('Startup')
    $Shell = New-Object -ComObject WScript.Shell
    $Shortcut = $Shell.CreateShortcut((Join-Path $Startup 'BlackMamba QuickVault.lnk'))
    $Shortcut.TargetPath = Join-Path $Root '.venv\Scripts\pythonw.exe'
    $Shortcut.Arguments = '-m quickvault start'
    $Shortcut.IconLocation = (Join-Path $Root 'src\quickvault\assets\quickvault.ico') + ',0'
    $Shortcut.WorkingDirectory = $Root
    $Shortcut.Save()
}
Write-Host 'Klipwel / BlackMamba QuickVault installed and Doctor checks passed.'
if ($Launch) {
    & $Python -m quickvault start
    Assert-Exit
} else {
    Write-Host 'Run scripts\start.ps1'
}
