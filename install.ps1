[CmdletBinding()]
param([switch]$Quiet)
$ErrorActionPreference = "Stop"

$repoRaw = "https://raw.githubusercontent.com/angro-raja/local-pwd-manager/main"
$srcDir = if ($MyInvocation.MyCommand.Path) { Split-Path -Parent $MyInvocation.MyCommand.Path } else { $null }
$baseDir = Join-Path $env:USERPROFILE ".local-pwd-manager"
$destDir = Join-Path $baseDir "bin"

New-Item -ItemType Directory -Force -Path $destDir | Out-Null

foreach ($f in @("pwdmanager.py", "pwdmanager.bat")) {
    $destFile = Join-Path $destDir $f
    $localFile = if ($srcDir) { Join-Path $srcDir $f } else { $null }

    if ($localFile -and (Test-Path $localFile)) {
        Copy-Item $localFile $destFile -Force
    } else {
        if (-not $Quiet) { Write-Output "[INFO] Downloading $f..." }
        Invoke-WebRequest -Uri "$repoRaw/$f" -OutFile $destFile -UseBasicParsing
    }
}

$destNorm = $destDir.TrimEnd("\")
$userParts = @(([Environment]::GetEnvironmentVariable("Path", "User") -split ";") | Where-Object { $_.Trim() -ne "" })
if (-not ($userParts | Where-Object { $_.TrimEnd("\") -ieq $destNorm })) {
    [Environment]::SetEnvironmentVariable("Path", (($userParts + $destDir) -join ";"), "User")
}
if (-not (($env:Path -split ";") | Where-Object { $_.TrimEnd("\") -ieq $destNorm })) {
    $env:Path = "$env:Path;$destDir"
}

if (-not $Quiet) {
    Write-Output "[OK] Installed pwdmanager -> $destDir"
    Write-Output "[INFO] Open a new terminal window and run: pwdmanager"
}
