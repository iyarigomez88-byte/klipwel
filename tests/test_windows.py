import sys
import tempfile
import unittest
from pathlib import Path
from quickvault.security import dpapi, load_key
from quickvault.storage import Vault

@unittest.skipUnless(sys.platform=="win32","Requires Windows DPAPI")
class WindowsTests(unittest.TestCase):
    def test_dpapi_roundtrip(self):
        self.assertEqual(dpapi(dpapi(b"test",True),False),b"test")
    def test_persisted_key(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            key=load_key(root)
            v=Vault(root/"vault.sqlite3",key)
            try: v.add("note","test")
            finally: v.close()
            self.assertEqual(load_key(root),key)
