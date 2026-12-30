"""Qt smoke tests with isolated storage and synthetic text, no physical hooks."""
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HAS_QT = importlib.util.find_spec("PySide6") is not None

@unittest.skipUnless(HAS_QT, "PySide6 not installed")
class OverlaySmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        from quickvault.config import Config
        from quickvault.storage import Vault
        from quickvault.ui import Overlay
        self.work = tempfile.TemporaryDirectory()
        self.root = Path(self.work.name)
        self.vault = Vault(self.root / "vault.sqlite3", os.urandom(32))
        self.ui = Overlay(self.root, Config(), self.vault)

    def tearDown(self):
        self.ui.cb.dataChanged.disconnect(self.ui.clipboard_changed)
        self.ui.hide()
        self.ui.deleteLater()
        self.app.processEvents()
        self.vault.close()
        self.work.cleanup()

    def test_note_create_search_copy_and_pin(self):
        self.ui.new()
        self.ui.editor.setPlainText("Demo Klipwel: nota sintetica")
        self.ui.save_note()
        self.assertEqual(len(self.vault.items("note")), 1)
        self.ui.search.setText("sintetica")
        self.assertEqual(self.ui.list.count(), 1)
        self.ui.list.setCurrentRow(0)
        self.assertEqual(self.ui.editor.toPlainText(), "Demo Klipwel: nota sintetica")
        self.ui.copy()
        self.assertEqual(self.ui.cb.text(), "Demo Klipwel: nota sintetica")
        self.ui.pin()
        self.assertEqual(len(self.vault.items(favorites=True)), 1)

    def test_capture_and_toggle(self):
        self.ui.capture.setChecked(True)
        self.ui.cb.setText("Demo Klipwel: clip sintetico")
        self.app.processEvents()
        self.assertEqual(self.vault.items("clipboard")[0].text, "Demo Klipwel: clip sintetico")
        self.ui.capture.setChecked(False)
        self.ui.cb.setText("Demo: do not store")
        self.app.processEvents()
        self.assertEqual(len(self.vault.items("clipboard")), 1)
        self.ui.toggle()
        self.assertTrue(self.ui.isVisible())
        self.ui.toggle()
        self.assertFalse(self.ui.isVisible())
