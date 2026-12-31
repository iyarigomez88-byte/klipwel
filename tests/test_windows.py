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

    def test_paste_safety_no_target(self):
        import ctypes
        from quickvault.wininput import INPUT,Target,valid_target,paste_if_focused
        self.assertEqual(ctypes.sizeof(INPUT),40 if ctypes.sizeof(ctypes.c_void_p)==8 else 28)
        self.assertFalse(valid_target(None))
        self.assertFalse(paste_if_focused(Target(0,0)))
