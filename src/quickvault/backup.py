"""Verified, local-only snapshots; never export a plaintext key or private text."""
import hashlib
import json
import shutil
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from .security import Cipher, load_key
from .storage import Vault

DB = "vault.sqlite3"
KEY = "key.dpapi"
CONFIG = "config.json"
MANIFEST = "manifest.json"
MAX_MANIFEST_BYTES = 16_384

def backup_directory(root: Path) -> Path:
    return root.parent / "QuickVault-backups"

def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()

def _verify_database(folder: Path):
    """Authenticate every payload without printing or storing plaintext."""
    cipher = Cipher(load_key(folder,create=False))
    db = sqlite3.connect((folder/DB).resolve().as_uri()+"?mode=ro",uri=True,timeout=10)
    try:
        if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
            raise ValueError("Database integrity check failed")
        # The original schema and authenticated AAD remain unchanged.
        for row_id,kind,payload in db.execute("SELECT id,kind,payload FROM items"):
            cipher.open(payload,Vault.aad(row_id,kind))
    finally:
        db.close()

def verify_backup(folder: Path):
    folder=Path(folder).resolve()
    manifest_path=folder/MANIFEST
    if manifest_path.is_symlink() or not manifest_path.is_file() or manifest_path.stat().st_size>MAX_MANIFEST_BYTES:
        raise ValueError("Invalid manifest")
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest,dict) or manifest.get("format")!=1:
        raise ValueError("Unsupported backup format")
    files=manifest.get("files")
    if not isinstance(files,dict) or set(files) not in ({DB,KEY},{DB,KEY,CONFIG}):
        raise ValueError("Invalid backup file list")
    # An unmanifested SQLite WAL or journal could change what a read-only
    # connection sees. Verified snapshots must be self-contained.
    for suffix in ("-wal", "-shm", "-journal"):
        sidecar = folder / (DB + suffix)
        if sidecar.exists() or sidecar.is_symlink():
            raise ValueError("Unexpected SQLite sidecar")
    if CONFIG not in files and ((folder/CONFIG).exists() or (folder/CONFIG).is_symlink()):
        raise ValueError("Unmanifested configuration")
    for name,expected in files.items():
        p=folder/name
        if p.is_symlink() or not p.is_file() or not isinstance(expected,str) or _sha256(p)!=expected:
            raise ValueError("Backup checksum failed")
    if CONFIG in files:
        from .config import Config
        Config.load(folder)
    _verify_database(folder)
    return folder

def create_backup(root: Path, destination: Path|None=None):
    """Snapshot committed SQLite rows including WAL, copy protected key/config, then verify."""
    root=Path(root).resolve()
    parent=Path(destination or backup_directory(root)).resolve()
    if parent==root or root in parent.parents:
        raise ValueError("Backup destination must be outside the vault")
    for required in (DB,KEY):
        if not (root/required).is_file():
            raise FileNotFoundError("Vault or protected key not initialized")
    parent.mkdir(parents=True,exist_ok=True)
    # Keep unfinished snapshots visibly marked; the final name appears only after verification.
    tmp=Path(tempfile.mkdtemp(prefix=".partial-",dir=parent))
    final=parent/("QuickVault-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")+
                  "-"+tmp.name.removeprefix(".partial-"))
    try:
        src=sqlite3.connect((root/DB).as_uri()+"?mode=ro",uri=True,timeout=5)
        try:
            out=sqlite3.connect(tmp/DB,timeout=5)
            try:
                # A finite deadline prevents an indefinite backup during intensive writes.
                import time
                deadline=time.monotonic()+30
                def progress(_status,_remaining,_total):
                    if time.monotonic()>deadline:
                        raise TimeoutError("Snapshot exceeded time limit")
                src.backup(out,pages=64,sleep=0.05,progress=progress)
                # Keep a self-contained copy; no dependency on source WAL/SHM.
                out.execute("PRAGMA journal_mode=DELETE")
            finally:
                out.close()
        finally:
            src.close()
        shutil.copy2(root/KEY,tmp/KEY)
        if (root/CONFIG).is_file():
            shutil.copy2(root/CONFIG,tmp/CONFIG)
        names=[DB,KEY]+([CONFIG] if (tmp/CONFIG).is_file() else [])
        manifest={"format":1,"created_utc":datetime.now(timezone.utc).isoformat(),
                  "files":{name:_sha256(tmp/name) for name in names}}
        (tmp/MANIFEST).write_text(json.dumps(manifest,indent=2),encoding="utf-8")
        verify_backup(tmp)
        if final.exists():
            raise FileExistsError("Backup destination already exists")
        tmp.rename(final)
        return final
    except BaseException:
        shutil.rmtree(tmp,ignore_errors=True)
        raise
