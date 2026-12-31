import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from quickvault.backup import create_backup, verify_backup
from quickvault.config import Config
from quickvault.storage import Vault

class BackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)/"vault"
        self.root.mkdir()
        self.key=os.urandom(32)
        # Fixture-only key wrapper; real DPAPI roundtrip is covered separately on Windows.
        (self.root/"key.dpapi").write_bytes(b"fixture-protected-key")
        self.v=Vault(self.root/"vault.sqlite3",self.key)
        self.secret="snapshot-private-text-example"
        self.v.add("note",self.secret)
        Config(theme="ocean").save(self.root)
    def tearDown(self):
        self.v.close()
        self.tmp.cleanup()
    def test_snapshot_live_wal_and_authentication(self):
        with patch("quickvault.backup.load_key",return_value=self.key):
            folder=create_backup(self.root)
            self.assertEqual(verify_backup(folder),folder)
            self.assertTrue((folder/"manifest.json").is_file())
            self.assertNotIn(self.secret.encode(),(folder/"vault.sqlite3").read_bytes())
            self.assertEqual((folder/"key.dpapi").read_bytes(),b"fixture-protected-key")
            self.v.add("note","after-snapshot")
            copy=Vault(folder/"vault.sqlite3",self.key)
            try: self.assertEqual([i.text for i in copy.items()],[self.secret])
            finally: copy.close()
    def test_reject_modified_and_nested_destination(self):
        with patch("quickvault.backup.load_key",return_value=self.key):
            folder=create_backup(self.root)
            with self.assertRaises(ValueError):
                create_backup(self.root,self.root/"backups")
            (folder/"key.dpapi").write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                verify_backup(folder)
    def test_reject_unmanifested_sqlite_sidecars(self):
        with patch("quickvault.backup.load_key",return_value=self.key):
            folder=create_backup(self.root)
            for suffix in ("-wal", "-shm", "-journal"):
                sidecar=folder/("vault.sqlite3"+suffix)
                sidecar.write_bytes(b"unmanifested")
                with self.assertRaises(ValueError):
                    verify_backup(folder)
                sidecar.unlink()
            self.assertEqual(verify_backup(folder),folder)
    def test_invalid_key_leaves_no_complete_snapshot(self):
        parent=Path(self.tmp.name)/"failed"
        with patch("quickvault.backup.load_key",return_value=os.urandom(32)):
            with self.assertRaises(Exception):
                create_backup(self.root,parent)
        self.assertFalse(list(parent.iterdir()))

@unittest.skipUnless(os.name=="nt","Windows DPAPI required")
class WindowsBackupTests(unittest.TestCase):
    def test_real_dpapi_backup(self):
        from quickvault.security import load_key
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"vault"
            key=load_key(root)
            v=Vault(root/"vault.sqlite3",key)
            try:
                v.add("note","windows-fixture")
                folder=create_backup(root)
                self.assertEqual(verify_backup(folder),folder)
            finally: v.close()
