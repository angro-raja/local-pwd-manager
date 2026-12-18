# local-pwd-manager (`pwdmanager`)

Lightweight, zero-dependency encrypted CLI/TUI password manager for Windows featuring a red/white terminal UI, per-action master password re-authentication, `PWV2` authenticated encryption, persistent brute-force backoff, and hidden clipboard copy with automatic clearing.

![pwdmanager UI](assets/ui-preview.png)

## Table of Contents

- [Features](#features)
- [Interactive Menu](#interactive-menu)
- [Security Architecture](#security-architecture)
- [Project Structure](#project-structure)
- [Installation & Removal](#installation--removal)
- [CLI Usage](#cli-usage)
- [Troubleshooting](#troubleshooting)

## Features

- **Zero external dependencies:** Built purely on the Python 3 standard library (`hashlib`, `hmac`, `secrets`, `getpass`, `argparse`, `ctypes`, `subprocess`).
- **Alternate-screen red/white TUI:** Uses `\033[?1049h` so stale headers and menus are cleared instead of stacking in terminal scrollback.
- **Per-action re-authentication:** Every interactive action (`List`, `Add password`, `Delete password`, `Change Master Password`) verifies the master password fresh.
- **Hidden clipboard copy:** Select an entry by number from the list to copy its password via `clip` without printing plaintext secrets to the console; automatically cleared after 15 seconds if still present.
- **Automatic password generation:** Leaving the password field empty on add/update generates a strong random password with `secrets.choice`.
- **PWV2 with PWV1 compatibility:** Defaults to `PWV2` (`600,000` PBKDF2-HMAC-SHA256 iterations) and upgrades legacy `PWV1` vaults (`390,000` iterations) on save.

## Interactive Menu

Running `pwdmanager` with no arguments opens the menu:

```text
  [1] List
  [2] Add password
  [3] Delete password
  [4] Change Master Password
  [0] Exit
```

- **[1] List:** Prompts for the master password, optionally filters by platform or username/email (`Enter` = all), and copies the chosen password to the clipboard without showing it.
- **[2] Add password:** Prompts for the master password, collects `Platform`, `Username/email`, and `Password` (or generates one), and updates matching `(platform, user)` entries in place.
- **[3] Delete password:** Prompts for the master password, lets you select an entry, and requires typing `DELETE` to confirm.
- **[4] Change Master Password:** Requires the current master password first, verifies that the new one differs, confirms it, and re-encrypts the vault with a fresh salt, nonce, and HMAC.
- **[0] Exit:** Exits the alternate screen buffer cleanly.

## Security Architecture

- **KDF & key split:** PBKDF2-HMAC-SHA256 (`600,000` iterations in `PWV2`, `dklen=64`) split into independent encryption and HMAC keys.
- **Authenticated encryption:** Random 16-byte `salt` and `nonce`, SHA-256 counter-mode keystream XOR, and HMAC-SHA256 verification using `hmac.compare_digest`.
- **Rate limiting:** Failed attempts record exponential backoff (up to 60 seconds) in `.lockstate`.
- **Safe persistence:** Writes via `.tmp`, keeps a temporary `.bak` fallback during replacement, and leaves vault files outside the repository (`%USERPROFILE%\.local-pwd-manager\vault.pw` by default).
- **Windows directory hardening:** Applies `icacls` inheritance removal and user-scoped permissions on the vault folder.

## Project Structure

- `pwdmanager.py` — TUI/CLI entry point, crypto engine, lockout handling, and clipboard auto-clear.
- `pwdmanager.bat` — Windows launcher preferring `py -3`, falling back to `python`.
- `install.ps1` — Copies `pwdmanager.py` and `pwdmanager.bat` to `%LOCALAPPDATA%\local-pwd-manager` and updates User `PATH`.
- `uninstall.ps1` — Removes the installed binaries, cleans User `PATH`, and keeps the vault unless `-PurgeVault` is passed.
- `.gitignore` — Excludes caches, temporary files, and local vault artifacts.
- `assets/ui-preview.png` — Terminal UI preview image.

## Installation & Removal

### Install (from cloned repo or temp folder)

```powershell
git clone [https://github.com/angro-raja/local-pwd-manager.git](https://github.com/angro-raja/local-pwd-manager.git) "$env:TEMP\local-pwd-manager"
powershell -ExecutionPolicy Bypass -File "$env:TEMP\local-pwd-manager\install.ps1"
```

Or, if you are already inside the repository:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Open a new **CMD** window so updated `PATH` entries take effect.

### Uninstall

```powershell
powershell -ExecutionPolicy Bypass -File "$env:TEMP\local-pwd-manager\uninstall.ps1"
```

Or, from inside the repository:

```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
```

To also delete the local vault directory (`%USERPROFILE%\.local-pwd-manager`):

```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall.ps1 -PurgeVault
```

## CLI Usage

```cmd
pwdmanager
pwdmanager add github user@example.com
pwdmanager copy github --seconds 15
pwdmanager passwd
```

## Troubleshooting

- **Lockout timer active:** Wait out the remaining seconds shown by the prompt; only remove `vault.pw.lockstate` if you know no unauthorized attempts occurred.
- **ACL/permission issues:** Reset permissions on `%USERPROFILE%\.local-pwd-manager` with `icacls` if external tools modified them.
- **Plain output:** Set `NO_COLOR=1` to disable ANSI colors.