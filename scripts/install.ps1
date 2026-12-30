param([switch]$AutoStart, [switch]$Launch)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
function Assert-Exit { if ($LASTEXITCODE -ne 0) { throw "Command failed: $LASTEXITCODE" } }
if (!(Test-Path (Join-Path $Root '.venv\Scripts\python.exe'))) {
    if (Get-Command py -ErrorAction SilentlyContinue) { & py -3.12 -m venv .venv; Assert-Exit }
    elseif (Get-Command python -ErrorAction SilentlyContinue) { & python -m venv .venv; Assert-Exit }
    else { throw 'Install Python 3.12 (64-bit) first.' }
}
$Python = Join-Path $Root '.venv\Scripts\python.exe'
& $Python -c "import sys; assert sys.version_info >= (3,12)"
Assert-Exit
& $Python -m pip install .
Assert-Exit
& $Python -m unittest discover -s tests -v
Assert-Exit
if ($AutoStart) {
    $Startup = [Environment]::GetFolderPath('Startup')
    $Shell = New-Object -ComObject WScript.Shell
    $Shortcut = $Shell.CreateShortcut((Join-Path $Startup 'BlackMamba QuickVault.lnk'))
    $Shortcut.TargetPath = Join-Path $Root '.venv\Scripts\pythonw.exe'
    $Shortcut.Arguments = '-m quickvault start'
    $Shortcut.WorkingDirectory = $Root
    $Shortcut.Save()
}
& $Python -m quickvault doctor --deep
Assert-Exit
Write-Host 'Klipwel installed and Doctor checks passed.'
if ($Launch) {
    & $Python -m quickvault start
    Assert-Exit
} else {
    Write-Host 'Run scripts\start.ps1'
}
