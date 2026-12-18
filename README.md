# local-pwd-manager (pwdmanager)

Zero-dependency encrypted Windows CLI/TUI password manager with a red/white terminal UI, per-action master password prompts, PWV2 encryption, .lockstate backoff, and hidden clipboard copy with 15s auto-clear.

![pwdmanager UI](assets/ui-preview.png)

## Menu

```text
  [1] List
  [2] Add password
  [3] Delete password
  [4] Change Master Password
  [0] Exit
```

## Install

```powershell
$src = "$env:USERPROFILE\.local-pwd-manager\src"
if (Test-Path $src) { Remove-Item $src -Recurse -Force }
git clone https://github.com/angro-raja/local-pwd-manager.git "$src"
powershell -ExecutionPolicy Bypass -File "$src\install.ps1"
```

## Uninstall

```powershell
$src = "$env:USERPROFILE\.local-pwd-manager\src"
powershell -ExecutionPolicy Bypass -File "$src\uninstall.ps1"
```

## Uninstall and wipe vault

```powershell
$src = "$env:USERPROFILE\.local-pwd-manager\src"
powershell -ExecutionPolicy Bypass -File "$src\uninstall.ps1" -PurgeVault
```

## Usage

```cmd
pwdmanager
pwdmanager add github user@example.com
pwdmanager copy github --seconds 15
pwdmanager passwd
```

## Storage

- Binaries: %USERPROFILE%\.local-pwd-manager\bin
- Vault & lock state: %USERPROFILE%\.local-pwd-manager\vault.pw (override with LOCAL_PWD_VAULT)
