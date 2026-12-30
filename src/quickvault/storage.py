"""No plaintext titles, text or persistent full-text indexes."""
from dataclasses import dataclass
from pathlib import Path
import sqlite3
import time
import uuid
from .security import Cipher

@dataclass(frozen=True)
class Item:
    id: str
    kind: str
    text: str
    created: float
    pinned: bool

class Vault:
    def __init__(self, path: Path, key: bytes):
        self.cipher = Cipher(key)
        self.db = sqlite3.connect(path)
        try:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA secure_delete=ON")
            self.db.execute("""CREATE TABLE IF NOT EXISTS items(
                id TEXT PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('clipboard','note')),
                payload BLOB NOT NULL, created REAL NOT NULL,
                pinned INTEGER NOT NULL DEFAULT 0 CHECK(pinned IN (0,1)))""")
            self.db.commit()
        except Exception:
            self.db.close()
            raise

    @staticmethod
    def aad(id, kind):
        return f"quickvault:v1:{id}:{kind}".encode()

    def add(self, kind: str, text: str) -> str:
        if kind not in ("clipboard", "note") or not text.strip():
            raise ValueError("Elemento vacío o tipo incorrecto")
        id = uuid.uuid4().hex
        with self.db:
            self.db.execute("INSERT INTO items VALUES(?,?,?,?,0)",
                            (id, kind, self.cipher.seal(text, self.aad(id,kind)), time.time()))
        return id

    def items(self, kind=None, query="", favorites=False):
        rows = self.db.execute("SELECT id,kind,payload,created,pinned FROM items ORDER BY pinned DESC, created DESC")
        result = []
        for id, k, payload, created, pinned in rows:
            if (kind and k != kind) or (favorites and not pinned):
                continue
            text = self.cipher.open(payload, self.aad(id,k))
            if query.casefold() in text.casefold():
                result.append(Item(id,k,text,created,bool(pinned)))
        return result

    def edit_note(self, id, text):
        if not text.strip():
            raise ValueError("Nota vacía")
        with self.db:
            self.db.execute("UPDATE items SET payload=? WHERE id=? AND kind='note'",
                            (self.cipher.seal(text,self.aad(id,"note")),id))

    def pin(self, id, pinned):
        with self.db:
            self.db.execute("UPDATE items SET pinned=? WHERE id=?", (int(pinned),id))

    def delete(self, id):
        with self.db:
            self.db.execute("DELETE FROM items WHERE id=?", (id,))

    def clear_history(self):
        with self.db:
            self.db.execute("DELETE FROM items WHERE kind='clipboard' AND pinned=0")

    def prune(self, limit, days):
        with self.db:
            self.db.execute("DELETE FROM items WHERE kind='clipboard' AND pinned=0 AND created<?",
                            (time.time()-days*86400,))
            self.db.execute("""DELETE FROM items WHERE id IN
                (SELECT id FROM items WHERE kind='clipboard' AND pinned=0
                ORDER BY created DESC LIMIT -1 OFFSET ?)""", (limit,))

    def close(self):
        self.db.close()
