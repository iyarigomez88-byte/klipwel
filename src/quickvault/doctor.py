"""Non-destructive diagnostic checks; no private payloads in reports."""
import importlib.util
import json
import platform
import sqlite3
import sys
import tempfile
from pathlib import Path
from .config import Config

def diagnose(root: Path, deep=False):
    checks = []
    def add(name, status, detail):
        checks.append(dict(check=name,status=status,detail=detail))
    add("Python", "PASS" if sys.version_info >= (3,12) else "FAIL", platform.python_version())
    windows = sys.platform == "win32"
    add("Windows", "PASS" if windows else "WARN", platform.system())
    for module in ("cryptography","PySide6"):
        add(module,"PASS" if importlib.util.find_spec(module) else "FAIL","Dependency availability")
    assets = Path(__file__).resolve().parent / "assets"
    add("Brand assets", "PASS" if all((assets / n).is_file() for n in ("icon.png","quickvault.ico","splash.jpg")) else "FAIL", "Icon, Windows ICO and splash")
    try:
        cfg = Config.load(root)
        add("Configuration","PASS","Valid configuration; capture "+("enabled" if cfg.capture else "paused"))
    except Exception as e:
        add("Configuration","FAIL",type(e).__name__)
    try:
        import os
        from .security import Cipher
        from .storage import Vault
        key = os.urandom(32)
        cipher = Cipher(key)
        if cipher.open(cipher.seal("doctor", b"test"), b"test") != "doctor":
            raise ValueError("AES roundtrip failed")
        with tempfile.TemporaryDirectory() as d:
            v = Vault(Path(d)/"test.sqlite3",key)
            try:
                v.add("note","doctor")
                if v.items()[0].text != "doctor" or v.db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise ValueError("SQLite roundtrip failed")
            finally: v.close()
        add("AES and SQLite fixture","PASS","Isolated encrypted roundtrip")
    except Exception as e:
        add("AES and SQLite fixture","FAIL",type(e).__name__)
    if windows:
        try:
            from .security import dpapi
            if dpapi(dpapi(b"doctor",True),False) != b"doctor":
                raise ValueError("DPAPI roundtrip failed")
            add("DPAPI","PASS","Current Windows user roundtrip")
        except Exception as e:
            add("DPAPI","FAIL",type(e).__name__)
    else:
        add("DPAPI","SKIP","Windows required")
    dbpath = root/"vault.sqlite3"
    if dbpath.exists():
        db = None
        try:
            db = sqlite3.connect(dbpath.resolve().as_uri()+"?mode=ro",uri=True)
            check = "integrity_check" if deep else "quick_check"
            ok = all(r[0]=="ok" for r in db.execute("PRAGMA "+check))
            add("Vault integrity","PASS" if ok else "FAIL",check)
            if windows:
                from .security import Cipher, load_key
                from .storage import Vault
                cipher = Cipher(load_key(root,create=False))
                if deep:
                    for id,kind,payload in db.execute("SELECT id,kind,payload FROM items"):
                        cipher.open(payload,Vault.aad(id,kind))
                add("Vault key","PASS","All records authenticated" if deep else "DPAPI key readable")
            else:
                add("Vault key","SKIP","Windows user required")
        except Exception as e:
            add("Vault access","FAIL",type(e).__name__)
        finally:
            if db is not None: db.close()
    else:
        add("Vault integrity","SKIP","No vault initialized yet")
    for name in ("Physical middle-click hook","Clipboard integration","Overlay and multi-monitor"):
        add(name,"MANUAL","Run QuickVault in interactive Windows desktop")
    add("Autostart","MANUAL","Inspect Startup shortcut; optional installation")
    return checks

def render(checks, as_json=False):
    if as_json:
        return json.dumps({"healthy":not any(c["status"]=="FAIL" for c in checks),"checks":checks},indent=2)
    return "BLACKMAMBA QUICKVAULT DOCTOR\n"+"\n".join(
        f'[{c["status"]:6}] {c["check"]}: {c["detail"]}' for c in checks)

def repair_config(root):
    """Explicit repair: only replace invalid config, preserve original."""
    import shutil
    import time
    p = root/"config.json"
    try:
        Config.load(root)
        return "Configuration valid; no changes."
    except (ValueError, TypeError, UnicodeError):
        backup = root / f"config.invalid.{time.time_ns()}.json"
        shutil.copy2(p,backup)
        Config().save(root)
        return "Invalid configuration backed up and reset; capture paused."
