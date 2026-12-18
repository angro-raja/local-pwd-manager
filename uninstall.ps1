[CmdletBinding()]
param([switch]$PurgeVault, [switch]$Quiet)
$ErrorActionPreference = "Stop"

$baseDir = Join-Path $env:USERPROFILE ".local-pwd-manager"
$destDir = Join-Path $baseDir "bin"
$destNorm = $destDir.TrimEnd("\")

$userParts = @(([Environment]::GetEnvironmentVariable("Path", "User") -split ";") | Where-Object {
    $_.Trim() -ne "" -and $_.TrimEnd("\") -ine $destNorm
})
[Environment]::SetEnvironmentVariable("Path", ($userParts -join ";"), "User")
$env:Path = ((($env:Path -split ";") | Where-Object {
    $_.Trim() -ne "" -and $_.TrimEnd("\") -ine $destNorm
}) -join ";")

if (Test-Path $destDir) { Remove-Item $destDir -Recurse -Force }
if ($PurgeVault -and (Test-Path $baseDir)) { Remove-Item $baseDir -Recurse -Force }

if (-not $Quiet) {
    Write-Output "[OK] Uninstalled -> $destDir"
    if (-not $PurgeVault) { Write-Output "[INFO] Vault kept in $baseDir (use -PurgeVault to remove all)." }
}