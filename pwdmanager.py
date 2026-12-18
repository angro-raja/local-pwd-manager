import argparse
import ctypes
import getpass
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time

BASE_DIR = os.path.join(os.path.expanduser("~"), ".local-pwd-manager")
VAULT_PATH = os.getenv("LOCAL_PWD_VAULT", os.path.join(BASE_DIR, "vault.pw"))
LOCK_PATH = VAULT_PATH + ".lockstate"
MAGIC_V1, MAGIC_V2 = b"PWV1", b"PWV2"
ITERS_V1, ITERS_V2 = 390_000, 600_000
MIN_LEN = 10
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$%^&*_-+"

R = "\033[0m"
B = "\033[1m"
RED = "\033[38;2;239;68;68m"
CRIM = "\033[38;2;185;28;28m"
DRK = "\033[38;2;127;29;29m"
W = "\033[38;2;255;255;255m"
SW = "\033[38;2;241;245;249m"
RBG = "\033[48;2;153;27;27m"

ALT_ENTER = "\033[?1049h"
ALT_EXIT = "\033[?1049l"
CLEAR_SCREEN = "\033[2J\033[H"
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

_APP_MODE = False


def _colors_enabled() -> bool:
    return not os.getenv("NO_COLOR") and sys.stdout.isatty()


def enable_vt() -> None:
    if os.name == "nt":
        try:
            k32 = ctypes.windll.kernel32
            for std_id in (-11, -12):
                handle = k32.GetStdHandle(std_id)
                mode = ctypes.c_ulong()
                if k32.GetConsoleMode(handle, ctypes.byref(mode)):
                    k32.SetConsoleMode(handle, mode.value | 0x0004)
        except Exception:
            pass
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            try:
                s.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def enter_app_mode() -> None:
    global _APP_MODE
    if _colors_enabled() and not _APP_MODE:
        sys.stdout.write(ALT_ENTER + CLEAR_SCREEN)
        sys.stdout.flush()
        _APP_MODE = True


def exit_app_mode() -> None:
    global _APP_MODE
    if _APP_MODE:
        sys.stdout.write(ALT_EXIT)
        sys.stdout.flush()
        _APP_MODE = False


def clear_view() -> None:
    if _colors_enabled():
        sys.stdout.write(CLEAR_SCREEN)
        sys.stdout.flush()


def c(t: str, st: str) -> str:
    return f"{st}{t}{R}" if _colors_enabled() else t


def vis_len(t: str) -> int:
    return len(ANSI_RE.sub("", t or ""))


def frame_width() -> int:
    cols = shutil.get_terminal_size((80, 24)).columns
    return max(56, min(cols - 2, 92))


def banner(sub: str = "LOCKED") -> None:
    w = frame_width()
    inner = w - 2
    left = " PWDMANAGER"
    badge = f" {sub} "
    pad = max(1, inner - len(left) - len(badge))
    print(c("╔" + "═" * inner + "╗", CRIM))
    print(
        c("║", CRIM)
        + c(left, B + W)
        + (" " * pad)
        + c(badge, RBG + W + B)
        + c("║", CRIM)
    )
    print(c("╚" + "═" * inner + "╝", CRIM))


def box(title: str, lines: list[str]) -> None:
    w = frame_width()
    inner = w - 4
    label = f" {title} "
    dash_len = max(1, inner - len(label))
    print(c("┌" + label + "─" * dash_len + "┐", DRK))
    for ln in lines:
        clipped = ln
        while vis_len(clipped) > inner and len(clipped) > 1:
            clipped = clipped[:-1]
        pad = max(0, inner - vis_len(clipped))
        print(c("│", DRK) + clipped + (" " * pad) + c("│", DRK))
    print(c("└" + "─" * inner + "┘", DRK))


def ok(m: str) -> None:
    print(f"{c('✓', RED + B)} {c(m, W)}")


def warn(m: str) -> None:
    print(f"{c('!', B + RED)} {c(m, W)}")


def fail(m: str) -> None:
    print(f"{c('✕', B + RED)} {c(m, RED)}", file=sys.stderr)


def pause(msg: str = "Press Enter to continue...") -> None:
    try:
        input(f"\n{c(msg, SW)}")
    except EOFError:
        pass


def harden_dir(path: str) -> None:
    if os.name == "nt" and os.path.isdir(path):
        u = os.getenv("USERNAME")
        d = os.getenv("USERDOMAIN")
        ident = f"{d}\\{u}" if (d and u) else u
        if ident:
            subprocess.run(
                ["icacls", path, "/inheritance:r", "/grant:r", f"{ident}:(OI)(CI)F"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )


def check_lock() -> None:
    if os.path.isfile(LOCK_PATH):
        try:
            with open(LOCK_PATH, "r", encoding="utf-8") as f:
                st = json.load(f)
            rem = int(round(float(st.get("until", 0)) - time.time()))
            if rem > 0:
                raise ValueError(f"Locked for {rem}s due to failed attempts.")
        except ValueError:
            raise
        except Exception:
            pass


def fail_lock() -> int:
    fails = 0
    if os.path.isfile(LOCK_PATH):
        try:
            with open(LOCK_PATH, "r", encoding="utf-8") as f:
                fails = int(json.load(f).get("fails", 0))
        except Exception:
            fails = 0
    fails += 1
    delay = min(60, 2 ** min(fails, 5))
    os.makedirs(os.path.dirname(os.path.abspath(LOCK_PATH)), exist_ok=True)
    with open(LOCK_PATH, "w", encoding="utf-8") as f:
        json.dump({"fails": fails, "until": time.time() + delay}, f)
    return delay


def clear_lock() -> None:
    if os.path.isfile(LOCK_PATH):
        try:
            os.remove(LOCK_PATH)
        except OSError:
            pass


def derive(master: str, salt: bytes, iters: int) -> tuple[bytes, bytes]:
    dk = hashlib.pbkdf2_hmac("sha256", master.encode("utf-8"), salt, iters, dklen=64)
    return dk[:32], dk[32:]


def ks(ek: bytes, nonce: bytes, n: int) -> bytes:
    out = bytearray()
    ctr = 0
    while len(out) < n:
        out.extend(hashlib.sha256(ek + nonce + ctr.to_bytes(4, "big")).digest())
        ctr += 1
    return bytes(out[:n])


def encrypt_vault(entries: list[dict[str, str]], master: str) -> bytes:
    salt, nonce = secrets.token_bytes(16), secrets.token_bytes(16)
    ek, mk = derive(master, salt, ITERS_V2)
    pt = json.dumps({"version": 2, "entries": entries}, ensure_ascii=False).encode("utf-8")
    ct = bytes(a ^ b for a, b in zip(pt, ks(ek, nonce, len(pt))))
    payload = MAGIC_V2 + salt + nonce + ct
    return payload + hmac.new(mk, payload, hashlib.sha256).digest()


def decrypt_vault(blob: bytes, master: str) -> tuple[list[dict[str, str]], str]:
    if len(blob) < 68:
        raise ValueError("Corrupted vault.")
    if blob.startswith(MAGIC_V2):
        iters, ver = ITERS_V2, "PWV2"
    elif blob.startswith(MAGIC_V1):
        iters, ver = ITERS_V1, "PWV1"
    else:
        raise ValueError("Unknown vault format.")
    payload, tag = blob[:-32], blob[-32:]
    salt, nonce, ct = payload[4:20], payload[20:36], payload[36:]
    ek, mk = derive(master, salt, iters)
    if not hmac.compare_digest(tag, hmac.new(mk, payload, hashlib.sha256).digest()):
        raise ValueError("Wrong master password or tampered vault.")
    pt = bytes(a ^ b for a, b in zip(ct, ks(ek, nonce, len(ct))))
    data = json.loads(pt.decode("utf-8"))
    ents = data.get("entries")
    return ([dict(e) for e in ents if isinstance(e, dict)] if isinstance(ents, list) else []), ver


def vault_exists() -> bool:
    return os.path.isfile(VAULT_PATH)


def load_vault(master: str) -> tuple[list[dict[str, str]], str]:
    if not vault_exists():
        return [], "PWV2"
    with open(VAULT_PATH, "rb") as f:
        return decrypt_vault(f.read(), master)


def save_vault(entries: list[dict[str, str]], master: str) -> None:
    parent = os.path.dirname(os.path.abspath(VAULT_PATH))
    os.makedirs(parent, exist_ok=True)
    harden_dir(parent)
    blob = encrypt_vault(entries, master)
    tmp = VAULT_PATH + ".tmp"
    bak = VAULT_PATH + ".bak"
    with open(tmp, "wb") as f:
        f.write(blob)
    if vault_exists():
        shutil.copy2(VAULT_PATH, bak)
    try:
        os.replace(tmp, VAULT_PATH)
    except PermissionError:
        shutil.copy2(tmp, VAULT_PATH)
        if os.path.isfile(tmp):
            os.remove(tmp)
    except Exception:
        if os.path.isfile(bak):
            shutil.copy2(bak, VAULT_PATH)
        raise
    finally:
        for p in (tmp, bak):
            if os.path.isfile(p):
                try:
                    os.remove(p)
                except OSError:
                    pass


def gen_pw(length: int = 24) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(max(12, min(128, length))))


def copy_clip(secret: str, sec: int = 15) -> bool:
    if os.name != "nt" or not secret:
        return False
    subprocess.run(["clip"], input=secret, text=True, check=True)

    def _clr() -> None:
        time.sleep(max(5, sec))
        try:
            cur = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                text=True,
                stderr=subprocess.DEVNULL,
            ).rstrip("\r\n")
            if cur == secret:
                subprocess.run(
                    ["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value ''"],
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
        except Exception:
            pass

    threading.Thread(target=_clr, daemon=True).start()
    return True


def set_master() -> str:
    check_lock()
    clear_view()
    banner("SETUP")
    box("SET MASTER PASSWORD", [c("First run: create your master password.", W)])
    while True:
        p1 = getpass.getpass(f"\n{c('New master password:', RED + B)} ")
        if not p1:
            fail("Empty.")
            continue
        if len(p1) < MIN_LEN:
            warn(f"Short ({len(p1)} chars); {MIN_LEN}+ recommended.")
        p2 = getpass.getpass(f"{c('Confirm:', RED + B)} ")
        if p1 != p2:
            fail("Mismatch.")
            continue
        return p1


def verify_master(label: str = "Master password:") -> tuple[str, list[dict[str, str]], str]:
    check_lock()
    for _ in range(3):
        pw = getpass.getpass(f"\n{c(label, RED + B)} ")
        if not pw:
            fail("Empty.")
            continue
        try:
            ents, ver = load_vault(pw)
            clear_lock()
            return pw, ents, ver
        except ValueError as e:
            d = fail_lock()
            fail(f"{e} (locked {d}s)")
    raise ValueError("Too many failed attempts.")


def auth_for_action(action_title: str, label: str = "Master password:") -> tuple[str, list[dict[str, str]], str]:
    if not vault_exists():
        m = set_master()
        save_vault([], m)
        return m, [], "PWV2"
    clear_view()
    banner("LOCKED")
    box(action_title, [c("Master password required for this action.", W)])
    return verify_master(label)


def pick(ents: list[dict[str, str]], q: str = "") -> dict[str, str] | None:
    ql = q.strip().lower()
    shown = [
        e
        for e in ents
        if not ql or ql in e.get("platform", "").lower() or ql in e.get("user", "").lower()
    ]
    if not shown:
        warn("No matches.")
        return None
    box(
        f"VAULT ({len(shown)})",
        [
            f"{c(f'[{i}]', RED + B)} {c(e.get('platform', ''), W + B)}  {c(e.get('user', ''), SW)}"
            for i, e in enumerate(shown, 1)
        ],
    )
    raw = input(f"\n{c('Copy # (Enter=cancel):', RED + B)} ").strip()
    return shown[int(raw) - 1] if (raw.isdigit() and 1 <= int(raw) <= len(shown)) else None


def change_master() -> None:
    old_m, ents, ver = auth_for_action("CHANGE MASTER PASSWORD", "Current master password:")
    while True:
        nm = getpass.getpass(f"{c('New master password:', RED + B)} ")
        if not nm:
            fail("Empty.")
            continue
        if hmac.compare_digest(nm.encode(), old_m.encode()):
            warn("Must differ from current.")
            continue
        if getpass.getpass(f"{c('Confirm new:', RED + B)} ") != nm:
            fail("Mismatch.")
            continue
        break
    save_vault(ents, nm)
    ok(f"Changed ({ver} -> PWV2).")


def action_list() -> None:
    master, ents, ver = auth_for_action("LIST")
    if ver == "PWV1":
        save_vault(ents, master)
    clear_view()
    banner("UNLOCKED")
    q = input(f"\n{c('Filter (Enter=all):', SW)} ")
    chosen = pick(ents, q)
    if chosen and copy_clip(chosen.get("password", ""), 15):
        ok("Copied to clipboard (clears in 15s, hidden).")


def action_add(platform: str | None = None, user: str | None = None, password: str | None = None) -> None:
    master, ents, ver = auth_for_action("ADD PASSWORD")
    if ver == "PWV1":
        save_vault(ents, master)
    clear_view()
    banner("UNLOCKED")
    plat = (platform if platform is not None else input(f"\n{c('Platform:', W + B)} ")).strip()
    usr = (user if user is not None else input(f"{c('Username/email:', W + B)} ")).strip()
    if not plat or not usr:
        fail("Platform and username/email are required.")
        return
    pw = password if password is not None else (getpass.getpass(f"{c('Password (Enter=gen):', W + B)} ") or gen_pw())
    for it in ents:
        if (
            it.get("platform", "").lower() == plat.lower()
            and it.get("user", "").lower() == usr.lower()
        ):
            it["password"] = pw
            break
    else:
        ents.append({"platform": plat, "user": usr, "password": pw})
    save_vault(ents, master)
    ok(f"Saved [{plat}] {usr}")


def action_delete() -> None:
    master, ents, ver = auth_for_action("DELETE PASSWORD")
    if ver == "PWV1":
        save_vault(ents, master)
    clear_view()
    banner("UNLOCKED")
    chosen = pick(ents)
    if chosen and input(f"\n{c('Type DELETE:', RED + B)} ").strip() == "DELETE":
        ents = [e for e in ents if e is not chosen]
        save_vault(ents, master)
        ok("Deleted.")


def app_loop() -> None:
    enter_app_mode()
    try:
        if not vault_exists():
            m = set_master()
            save_vault([], m)
        while True:
            clear_view()
            banner("UNLOCKED")
            box(
                "MENU",
                [
                    f"{c('[1]', RED + B)} {c('List', W)}",
                    f"{c('[2]', RED + B)} {c('Add password', W)}",
                    f"{c('[3]', RED + B)} {c('Delete password', W)}",
                    f"{c('[4]', RED + B)} {c('Change Master Password', W)}",
                    f"{c('[0]', RED + B)} {c('Exit', SW)}",
                ],
            )
            ch = input(f"\n{c('Select:', RED + B)} ").strip()

            if ch in ("0", "q", "exit"):
                return
            if ch == "1":
                action_list()
                pause()
            elif ch == "2":
                action_add()
                pause()
            elif ch == "3":
                action_delete()
                pause()
            elif ch == "4":
                change_master()
                pause()
    finally:
        exit_app_mode()


def main() -> None:
    enable_vt()
    p = argparse.ArgumentParser(prog="pwdmanager")
    sub = p.add_subparsers(dest="cmd", required=False)
    p_add = sub.add_parser("add")
    p_add.add_argument("platform", nargs="?")
    p_add.add_argument("user", nargs="?")
    p_add.add_argument("password", nargs="?")
    p_cp = sub.add_parser("copy")
    p_cp.add_argument("query", nargs="?", default="")
    p_cp.add_argument("--seconds", type=int, default=15)
    sub.add_parser("passwd")
    args = p.parse_args()
    try:
        if not args.cmd:
            app_loop()
            return
        if args.cmd == "passwd":
            change_master()
        elif args.cmd == "add":
            action_add(args.platform, args.user, args.password)
        elif args.cmd == "copy":
            master, ents, _ = auth_for_action("COPY")
            clear_view()
            banner("UNLOCKED")
            chosen = pick(ents, args.query)
            if chosen and copy_clip(chosen.get("password", ""), args.seconds):
                ok("Copied.")
    except (ValueError, KeyboardInterrupt) as e:
        exit_app_mode()
        if isinstance(e, KeyboardInterrupt):
            sys.exit(130)
        fail(str(e))
        sys.exit(1)


if __name__ == "__main__":
    main()