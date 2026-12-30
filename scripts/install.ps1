param([switch]$AutoStart)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
function Assert-Exit { if ($LASTEXITCODE -ne 0) { throw "Command failed: $LASTEXITCODE" } }
if (Get-Command py -ErrorAction SilentlyContinue) { & py -3.12 -m venv .venv; Assert-Exit }
else { & python -m venv .venv; Assert-Exit }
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
Write-Host 'QuickVault installed. Run scripts\start.ps1'
