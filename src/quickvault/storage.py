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
        self.db = sqlite3.connect(path, timeout=5)
        try:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA secure_delete=ON")
            self.db.execute("""CREATE TABLE IF NOT EXISTS items(
                id TEXT PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('clipboard','note')),
                payload BLOB NOT NULL, created REAL NOT NULL,
                pinned INTEGER NOT NULL DEFAULT 0 CHECK(pinned IN (0,1)))""")
            # Metadata-only indexes; do not store a plaintext search index.
            self.db.execute("CREATE INDEX IF NOT EXISTS idx_items_kind_created ON items(kind, created)")
            self.db.execute("CREATE INDEX IF NOT EXISTS idx_items_retention ON items(kind, pinned, created)")
            self.db.commit()
        except Exception:
            self.db.close()
            raise

    @staticmethod
    def aad(id, kind):
        return f"quickvault:v1:{id}:{kind}".encode()

    def _insert(self, kind: str, text: str) -> str:
        if kind not in ("clipboard", "note") or not text.strip():
            raise ValueError("Elemento vacío o tipo incorrecto")
        id = uuid.uuid4().hex
        self.db.execute("INSERT INTO items VALUES(?,?,?,?,0)",
                        (id, kind, self.cipher.seal(text, self.aad(id,kind)), time.time()))
        return id

    def add(self, kind: str, text: str) -> str:
        with self.db:
            return self._insert(kind, text)

    def record_clipboard(self, text: str, limit: int, days: int) -> str:
        """Commit the new clip and its retention policy together or roll back both."""
        with self.db:
            id = self._insert("clipboard", text)
            self._prune(limit, days)
            return id

    def get(self, id: str) -> Item | None:
        """Re-read a selection before copying; return None if it was removed."""
        row = self.db.execute("SELECT id,kind,payload,created,pinned FROM items WHERE id=?", (id,)).fetchone()
        if row is None:
            return None
        id, kind, payload, created, pinned = row
        return Item(id, kind, self.cipher.open(payload, self.aad(id, kind)), created, bool(pinned))

    def items(self, kind=None, query="", favorites=False, *, order="desc", context=None, since=None, until=None):
        from .context import classify
        if order not in ("asc", "desc"):
            raise ValueError("Orden inválido")
        direction = "ASC" if order == "asc" else "DESC"
        clauses, params = [], []
        if kind:
            clauses.append("kind=?"); params.append(kind)
        if favorites:
            clauses.append("pinned=1")
        if since is not None:
            clauses.append("created>=?"); params.append(since)
        if until is not None:
            clauses.append("created<?"); params.append(until)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = self.db.execute(
            "SELECT id,kind,payload,created,pinned FROM items" + where
            + f" ORDER BY created {direction}, rowid {direction}", params)
        result = []
        needle = query.casefold()
        for id, k, payload, created, pinned in rows:
            text = self.cipher.open(payload, self.aad(id,k))
            if needle in text.casefold() and (not context or context in classify(text)):
                result.append(Item(id,k,text,created,bool(pinned)))
        return result

    def latest_clipboard_text(self):
        row=self.db.execute("SELECT id,kind,payload FROM items WHERE kind='clipboard' ORDER BY created DESC,rowid DESC LIMIT 1").fetchone()
        return self.cipher.open(row[2],self.aad(row[0],row[1])) if row else None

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

    def _prune(self, limit, days):
        if type(limit) is not int or type(days) is not int or limit < 1 or days < 1:
            raise ValueError("Retención inválida")
        self.db.execute("DELETE FROM items WHERE kind='clipboard' AND pinned=0 AND created<?",
                        (time.time()-days*86400,))
        self.db.execute("""DELETE FROM items WHERE id IN
            (SELECT id FROM items WHERE kind='clipboard' AND pinned=0
            ORDER BY created DESC, rowid DESC LIMIT -1 OFFSET ?)""", (limit,))

    def prune(self, limit, days):
        with self.db:
            self._prune(limit, days)

    def close(self):
        self.db.close()
