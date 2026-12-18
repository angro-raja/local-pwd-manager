[CmdletBinding()]
param([switch]$Quiet)
$ErrorActionPreference = "Stop"

$srcDir = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $srcDir -or -not (Test-Path $srcDir)) { $srcDir = (Get-Location).Path }

$baseDir = Join-Path $env:USERPROFILE ".local-pwd-manager"
$destDir = Join-Path $baseDir "bin"

foreach ($f in @("pwdmanager.py", "pwdmanager.bat")) {
    if (-not (Test-Path (Join-Path $srcDir $f))) { throw "Missing file: $f" }
}

New-Item -ItemType Directory -Force -Path $destDir | Out-Null
Copy-Item (Join-Path $srcDir "pwdmanager.py") (Join-Path $destDir "pwdmanager.py") -Force
Copy-Item (Join-Path $srcDir "pwdmanager.bat") (Join-Path $destDir "pwdmanager.bat") -Force

$destNorm = $destDir.TrimEnd("\")
$userParts = @(([Environment]::GetEnvironmentVariable("Path", "User") -split ";") | Where-Object { $_.Trim() -ne "" })
if (-not ($userParts | Where-Object { $_.TrimEnd("\") -ieq $destNorm })) {
    [Environment]::SetEnvironmentVariable("Path", (($userParts + $destDir) -join ";"), "User")
}
if (-not (($env:Path -split ";") | Where-Object { $_.TrimEnd("\") -ieq $destNorm })) {
    $env:Path = "$env:Path;$destDir"
}

if (-not $Quiet) {
    Write-Output "[OK] Installed -> $destDir"
    Write-Output "[INFO] Open a new CMD window and run: pwdmanager"
}