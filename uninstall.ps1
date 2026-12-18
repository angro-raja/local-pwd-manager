$ErrorActionPreference = "Stop"
$dst = Join-Path $env:LOCALAPPDATA "local-pwd-manager"
$u = [Environment]::GetEnvironmentVariable("Path","User")
if ($u) {
  $p = $u.Split(";") | Where-Object { $_.Trim() -and $_.TrimEnd("\") -ine $dst.TrimEnd("\") }
  [Environment]::SetEnvironmentVariable("Path", ($p -join ";"), "User")
}
if (Test-Path $dst) { Remove-Item $dst -Recurse -Force }
Write-Output "Uninstalled pwdmanager."
