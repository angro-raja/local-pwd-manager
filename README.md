# local-pwd-manager (`pwdmanager`)

Lightweight, zero-dependency encrypted CLI/TUI password manager for Windows featuring a red/white terminal UI, per-action master password re-authentication, authenticated encryption (`PWV2`), persistent brute-force backoff, and hidden clipboard copy with automatic clearing.

![pwdmanager UI](assets/ui-preview.png)

## Table of Contents

- [Key Features](#key-features)
- [Interactive Menu](#interactive-menu)
- [Security Architecture](#security-architecture)
- [File & Storage Layout](#file--storage-layout)
- [Installation & Removal](#installation--removal)
- [CLI Commands](#cli-commands)
- [Troubleshooting](#troubleshooting)

## Key Features

- **Zero external dependencies:** Uses only the Python 3 standard library (`hashlib`, `hmac`, `secrets`, `getpass`, `argparse`, `ctypes`, `subprocess`).
- **Alternate-screen TUI:** Runs inside an alternate terminal buffer (`\033[?1049h`) so stale `LOCKED`/`UNLOCKED` headers and menus are cleared instead of piling up in scrollback.
- **Per-action master password prompt:** No long-lived unlocked session in the interactive menu — every action (`List`, `Add password`, `Delete password`, `Change Master Password`) verifies the master password fresh.
- **Hidden clipboard copy:** Entries are selected by number and copied via `clip` without printing plaintext passwords to the terminal; automatically cleared after 15 seconds if the clipboard still holds that secret.
- **Automatic password generation:** Leaving the password prompt blank on add/update generates a random 24-character password using `secrets.choice`.
- **Backward-compatible upgrade:** Reads legacy `PWV1` vaults (`390,000` PBKDF2 iterations) and upgrades them to `PWV2` (`600,000` iterations) on save.

## Interactive Menu

Launching `pwdmanager` with no arguments opens the menu:

```text
  [1] List
  [2] Add password
  [3] Delete password
  [4] Change Master Password
  [0] Exit
```

- **[1] List:** Prompts for master password, optionally filters by platform or username/email (`Enter` = all), and copies the selected entry's password to the clipboard without displaying it.
- **[2] Add password:** Prompts for master password, then collects `Platform`, `Username/email`, and `Password` (or generates one). Matching `(platform, user)` pairs are updated in place.
- **[3] Delete password:** Prompts for master password, lets you pick an entry, and requires typing `DELETE` before removing it.
- **[4] Change Master Password:** Requires the current (old) master password first, checks that the new one differs, confirms it, and re-encrypts the vault with a fresh salt, nonce, and HMAC.
- **[0] Exit:** Leaves the alternate screen buffer and exits cleanly.

## Security Architecture

- **Key derivation:** PBKDF2-HMAC-SHA256 with **600,000 iterations** in `PWV2` (`dklen=64`), split into separate 32-byte encryption and HMAC keys.
- **Encryption & integrity:** Per-vault random 16-byte `salt` and 16-byte `nonce`, SHA-256 counter-mode keystream XOR, and **HMAC-SHA256** verification using `hmac.compare_digest`.
- **Master password handling:** Never written to disk; compared with constant-time checks during rotation.
- **Brute-force protection:** Failed attempts update `.lockstate` with exponential backoff up to 60 seconds across processes.
- **Atomic writes & recovery:** Writes to `vault.pw.tmp`, keeps a temporary `.bak` copy during replacement, and cleans up temporary artifacts.
- **Folder hardening (Windows):** Applies `icacls` inheritance removal and user-scoped grants on the vault directory.

## File & Storage Layout

Repository (`local-pwd-manager`):

- `pwdmanager.py` — Core TUI/CLI application, crypto engine, lockout logic, and clipboard helper.
- `pwdmanager.bat` — Launcher preferring `py -3`, falling back to `python`.
- `install.ps1` — Copies files to `%LOCALAPPDATA%\local-pwd-manager` and updates User `PATH`.
- `uninstall.ps1` — Removes `%LOCALAPPDATA%\local-pwd-manager` and cleans User `PATH`.
- `.gitignore` — Excludes caches, temp files, and any local vault artifacts.
- `assets/ui-preview.png` — Terminal UI screenshot.

Runtime data (outside the repository by default):

- `%USERPROFILE%\.local-pwd-manager\vault.pw` — Encrypted vault blob (override with `LOCAL_PWD_VAULT`).
- `%USERPROFILE%\.local-pwd-manager\vault.pw.lockstate` — Lockout / backoff state.

## Installation & Removal

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Open a new **CMD** window after installation so `PATH` changes take effect. To remove:

```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
```

## CLI Commands

```cmd
pwdmanager
pwdmanager add github user@example.com
pwdmanager copy github --seconds 15
pwdmanager passwd
```

## Troubleshooting

- **Temporary lockout:** Wait for the remaining backoff timer shown in the error message, or inspect/remove `vault.pw.lockstate` only if you are sure no attacker triggered it.
- **Permission errors on `vault.pw`:** Reset ACLs on `%USERPROFILE%\.local-pwd-manager` with `icacls` if permissions were altered externally.
- **Colors disabled:** Set `NO_COLOR=1` to disable ANSI escape sequences.