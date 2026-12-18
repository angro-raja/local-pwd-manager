$ErrorActionPreference = "Stop"
$src = Split-Path -Parent $MyInvocation.MyCommand.Path
$dst = Join-Path $env:LOCALAPPDATA "local-pwd-manager"
New-Item -ItemType Directory -Force -Path $dst | Out-Null
Copy-Item "$src\pwdmanager.py","$src\pwdmanager.bat" $dst -Force
$u = [Environment]::GetEnvironmentVariable("Path","User")
$p = @(); if ($u) { $p = $u.Split(";") | Where-Object { $_.Trim() } }
if (-not ($p | Where-Object { $_.TrimEnd("\") -ieq $dst.TrimEnd("\") })) {
  [Environment]::SetEnvironmentVariable("Path", (($p + $dst) -join ";"), "User")
}
if (-not (($env:Path -split ";") | Where-Object { $_.TrimEnd("\") -ieq $dst.TrimEnd("\") })) {
  $env:Path = "$env:Path;$dst"
}
Write-Output "Installed pwdmanager to $dst"
