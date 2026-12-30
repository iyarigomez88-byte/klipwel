$Shortcut = Join-Path ([Environment]::GetFolderPath('Startup')) 'BlackMamba QuickVault.lnk'
if (Test-Path $Shortcut) { Remove-Item -LiteralPath $Shortcut }
Write-Host 'Startup shortcut removed. Vault data unchanged.'
