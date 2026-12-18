# local-pwd-manager (pwdmanager)

Zero-dependency encrypted Windows CLI/TUI password manager with a red/white terminal UI, per-action master password prompts, PWV2 (PBKDF2-HMAC-SHA256 600k + HMAC-SHA256) encryption, .lockstate backoff, and hidden clipboard copy with 15s auto-clear.

![pwdmanager UI](assets/ui-preview.png)

## Menu

```text
  [1] List
  [2] Add password
  [3] Delete password
  [4] Change Master Password
  [0] Exit
```

## Install & Uninstall

### Install

```powershell
git clone https://[github.com/angro-raja/local-pwd-manager.git](https://github.com/angro-raja/local-pwd-manager.git) "C:\Users\user\.local-pwd-manager\src"
powershell -ExecutionPolicy Bypass -File "C:\Users\user\.local-pwd-manager\src\install.ps1"
```

### Uninstall

```powershell
powershell -ExecutionPolicy Bypass -File "C:\Users\user\.local-pwd-manager\src\uninstall.ps1"
```

### Uninstall and wipe vault

```powershell
powershell -ExecutionPolicy Bypass -File "C:\Users\user\.local-pwd-manager\src\uninstall.ps1" -PurgeVault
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
