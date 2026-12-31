import json
import os
import tempfile
import unittest
from pathlib import Path
from cryptography.exceptions import InvalidTag
from quickvault.clipboard import allowed, ClipboardHistory
from quickvault.config import Config
from quickvault.doctor import diagnose, render, repair_config
from quickvault.security import Cipher, load_key
from quickvault.storage import Vault

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.key = os.urandom(32)
        self.vault = Vault(self.root/"vault.sqlite3", self.key)
    def tearDown(self):
        self.vault.close()
        self.tmp.cleanup()
    def test_notes_crud_search_pin(self):
        id = self.vault.add("note","Secreto privado del usuario")
        self.vault.edit_note(id,"Texto actualizado")
        self.assertEqual(self.vault.items(query="ACTUALIZADO")[0].id,id)
        self.vault.pin(id,True)
        self.assertEqual(self.vault.items(favorites=True)[0].id,id)
        self.vault.delete(id)
        self.assertFalse(self.vault.items())
    def test_encryption_at_rest(self):
        marker = "encryption-marker-unique-12345678"
        id = self.vault.add("note",marker)
        blob = self.vault.db.execute("SELECT payload FROM items WHERE id=?",(id,)).fetchone()[0]
        self.assertNotIn(marker.encode(),blob)
        for p in self.root.glob("vault.sqlite3*"):
            self.assertNotIn(marker.encode(),p.read_bytes())
    def test_aead_tamper_and_aad(self):
        c = Cipher(self.key)
        b = c.seal("test",b"a")
        self.assertEqual(c.open(b,b"a"),"test")
        for payload,aad in [(b[:-1]+bytes([b[-1]^1]),b"a"),(b,b"b")]:
            with self.assertRaises(InvalidTag): c.open(payload,aad)
    def test_wrong_key(self):
        self.vault.add("note","test")
        other = Vault(self.root/"vault.sqlite3",os.urandom(32))
        try:
            with self.assertRaises(InvalidTag): other.items()
        finally: other.close()
    def test_nonce_unique(self):
        c=Cipher(self.key)
        self.assertNotEqual(c.seal("same",b"a"),c.seal("same",b"a"))
    def test_no_key_regeneration(self):
        with self.assertRaises(FileNotFoundError): load_key(self.root)
    def test_clipboard_opt_in_and_filter(self):
        self.assertFalse(allowed("hola",Config()))
        cfg=Config(capture=True)
        self.assertTrue(allowed("hola",cfg))
        self.assertFalse(allowed("password=secret",cfg))
        self.assertFalse(allowed("ghp_"+"a"*30,cfg))
        self.assertFalse(allowed("hola",cfg,concealed=True))
        self.assertFalse(allowed("x"*(cfg.max_chars+1),cfg))
    def test_dedup_and_retention(self):
        cfg=Config(capture=True,history_limit=2)
        h=ClipboardHistory(self.vault,cfg)
        self.assertTrue(h.ingest("first"))
        self.assertFalse(h.ingest("first"))
        self.vault.pin(self.vault.items()[0].id,True)
        for text in ["second","third","fourth"]: h.ingest(text)
        self.assertEqual({i.text for i in self.vault.items()},{"first","third","fourth"})
        self.vault.add("note","keep")
        self.vault.clear_history()
        self.assertEqual({i.text for i in self.vault.items()},{"first","keep"})
    def test_retention_age(self):
        id=self.vault.add("clipboard","old")
        with self.vault.db: self.vault.db.execute("UPDATE items SET created=0 WHERE id=?",(id,))
        self.vault.prune(5,1)
        self.assertFalse(self.vault.items())
    def test_config_validation_and_repair(self):
        f=self.root/"config.json"
        f.write_text('{"capture":"yes"}')
        with self.assertRaises(ValueError): Config.load(self.root)
        repair_config(self.root)
        self.assertFalse(Config.load(self.root).capture)
        self.assertEqual(len(list(self.root.glob("config.invalid.*.json"))),1)
    def test_doctor_no_private_payload(self):
        self.vault.add("note","doctor-private-marker")
        checks=diagnose(self.root,True)
        report=render(checks,True)
        self.assertNotIn("doctor-private-marker",report)
        self.assertTrue(any(c["check"]=="Vault integrity" and c["status"]=="PASS" for c in json.loads(report)["checks"]))
    def test_config_roundtrip(self):
        Config(capture=True,consume_middle=False).save(self.root)
        cfg=Config.load(self.root)
        self.assertTrue(cfg.capture)
        self.assertFalse(cfg.consume_middle)

class TransactionTests(unittest.TestCase):
    def test_retention_rollback_and_retry_same_sequence(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            vault = Vault(Path(d)/"vault.sqlite3", os.urandom(32))
            try:
                history = ClipboardHistory(vault, Config(capture=True, history_limit=1))
                self.assertTrue(history.ingest("previous", sequence=100))
                with patch.object(vault, "_prune", side_effect=RuntimeError("fixture failure")):
                    with self.assertRaises(RuntimeError):
                        history.ingest("new", sequence=101)
                self.assertEqual([i.text for i in vault.items()], ["previous"])
                self.assertEqual(history.last_sequence, 100)
                self.assertTrue(history.ingest("new", sequence=101))
                self.assertEqual([i.text for i in vault.items()], ["new"])
            finally:
                vault.close()

    def test_get_current_item_and_indexes_no_plaintext(self):
        with tempfile.TemporaryDirectory() as d:
            vault = Vault(Path(d)/"vault.sqlite3", os.urandom(32))
            try:
                id = vault.add("clipboard", "fixture payload")
                self.assertEqual(vault.get(id).text, "fixture payload")
                self.assertTrue(any(x[1] == "idx_items_retention" for x in vault.db.execute("PRAGMA index_list(items)")))
                vault.delete(id)
                self.assertIsNone(vault.get(id))
            finally:
                vault.close()

    def test_failed_config_replace_preserves_old_file(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            Config(capture=True).save(root)
            with patch.object(Path, "replace", side_effect=OSError("fixture failure")):
                with self.assertRaises(OSError):
                    Config(capture=False).save(root)
            self.assertTrue(Config.load(root).capture)
            self.assertFalse(list(root.glob(".config-*.tmp")))

if __name__ == "__main__": unittest.main()
