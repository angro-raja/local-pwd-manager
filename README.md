# local-pwd-manager (`pwdmanager`)

**Lightweight, zero-dependency encrypted Windows CLI/TUI password manager** featuring a crisp red/white terminal UI, per-action master password re-authentication, `PWV2` vault encryption (`PBKDF2-HMAC-SHA256` 600k iterations + `HMAC-SHA256`), persistent lockout backoff, and hidden clipboard copy with 15s auto-clear.

---

## Screenshots

### Menu
<img width="1130" height="280" alt="pwdmanager menu" src="https://github.com/user-attachments/assets/ed58ad1e-7a20-42b2-87c2-aee132fa4f64" />

### Password List & Hidden Copy
<img width="1148" height="360" alt="pwdmanager list" src="https://github.com/user-attachments/assets/9d59ee23-e57d-4911-aa3e-83a48a696689" />

---

## Install (One-Line PowerShell)

```powershell
irm https://raw.githubusercontent.com/angro-raja/local-pwd-manager/main/install.ps1 | iex
```

Installs `pwdmanager.py` and `pwdmanager.bat` into `%USERPROFILE%\.local-pwd-manager\bin` and adds it to your User `PATH`. Open a new terminal window after installation.

## Uninstall (One-Line PowerShell)

**Keep your encrypted vault:**
```powershell
irm https://raw.githubusercontent.com/angro-raja/local-pwd-manager/main/uninstall.ps1 | iex
```

**Uninstall AND permanently wipe your vault:**
```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/angro-raja/local-pwd-manager/main/uninstall.ps1))) -PurgeVault
```

---

## Security Highlights

- **Zero External Dependencies** — Built purely with the Python standard library.
- **PWV2 Vault Encryption** — `PBKDF2-HMAC-SHA256` (600,000 rounds) key derivation + `HMAC-SHA256` integrity authentication.
- **Per-Action Master Password** — Sensitive actions re-verify your master password.
- **Persistent Lockout Backoff** — `.lockstate` slows down repeated brute-force attempts across restarts.
- **Safe Clipboard Copy** — Copies secrets hidden from the terminal and automatically clears the clipboard after 15 seconds (configurable via `--seconds`).

---

## Usage

| Command | Description |
| --- | --- |
| `pwdmanager` | Launch the interactive red/white TUI menu |
| `pwdmanager add <name> <user>` | Add a new encrypted entry |
| `pwdmanager copy <name> --seconds 15` | Copy password to clipboard with auto-clear |
| `pwdmanager passwd` | Change master password and re-encrypt vault |

## Storage

- **Binaries:** `%USERPROFILE%\.local-pwd-manager\bin`
- **Encrypted vault & lock state:** `%USERPROFILE%\.local-pwd-manager\vault.pw` *(override via `LOCAL_PWD_VAULT` env var)*
