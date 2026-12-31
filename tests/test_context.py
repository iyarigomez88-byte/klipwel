import json
import tempfile
import unittest
import os
from pathlib import Path
from datetime import datetime, date
from unittest.mock import patch
from quickvault.context import classify, date_range, preview_text
from quickvault.storage import Vault
from quickvault.clipboard import ClipboardHistory
from quickvault.config import Config

class ContextTests(unittest.TestCase):
    def test_multiple_contexts(self):
        self.assertIn("link",classify("https://github.com/example"))
        self.assertIn("link",classify("github.com/example"))
        self.assertIn("email",classify("test@example.net"))
        self.assertIn("name",classify("Iyari Gómez"))
        self.assertIn("code",classify("python -m quickvault doctor"))
        self.assertIn("number",classify("2500 pesos"))
        self.assertTrue({"date","number"}.issubset(classify("30/12/2026 16:21:04")))
        self.assertEqual(classify("hola mundo"),("text",))

    def test_bounded_preview_and_indented_code(self):
        text="\n  python -m quickvault doctor\n"+"x"*100_000
        self.assertIn("code",classify(text))
        self.assertLessEqual(len(preview_text(text)),300)
        self.assertTrue(preview_text(text).startswith("python -m"))
        self.assertEqual(preview_text(" "*5000+"payload"),"(Sin texto visible al inicio)")

    def test_calendar_bounds(self):
        now=datetime(2026,12,30,18,30)
        start, end=date_range("today",now=now)
        self.assertEqual(datetime.fromtimestamp(start).date(),date(2026,12,30))
        self.assertEqual(datetime.fromtimestamp(end).date(),date(2026,12,31))
        start,_=date_range("7",now=now)
        self.assertEqual(datetime.fromtimestamp(start).date(),date(2026,12,24))
        start,end=date_range("day",date(2026,12,1),now)
        self.assertEqual(datetime.fromtimestamp(start).date(),date(2026,12,1))
        self.assertEqual(datetime.fromtimestamp(end).date(),date(2026,12,2))
        self.assertEqual(date_range("all"),(None,None))

    def test_equal_time_order_retention_and_favorites(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(Path(d)/"test.sqlite3",os.urandom(32))
            try:
                with patch("quickvault.storage.time.time",return_value=1700000000.0):
                    h=ClipboardHistory(v,Config(capture=True,history_limit=2))
                    for text in ("oldest","middle","newest"):
                        self.assertTrue(h.ingest(text))
                    self.assertEqual([i.text for i in v.items(order="asc")],["middle","newest"])
                    self.assertEqual([i.text for i in v.items(order="desc")],["newest","middle"])
                    v.pin(v.items(order="asc")[0].id,True)
                    self.assertEqual([i.text for i in v.items(order="desc")],["newest","middle"])
            finally: v.close()

    def test_combined_filter_in_memory(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(Path(d)/"test.sqlite3",os.urandom(32))
            try:
                for epoch, kind, text in ((100,"clipboard","https://example.com/first"),(200,"note","Iyari Gómez"),(300,"clipboard","https://example.com/latest")):
                    with patch("quickvault.storage.time.time",return_value=epoch):
                        v.add(kind,text)
                rows=v.items("clipboard","latest",context="link",since=150,until=400)
                self.assertEqual([i.text for i in rows],["https://example.com/latest"])
                self.assertEqual(len(v.items(context="name")),1)
                columns={r[1] for r in v.db.execute("PRAGMA table_info(items)")}
                self.assertEqual(columns,{"id","kind","payload","created","pinned"})
            finally: v.close()

    def test_config_migration(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"config.json").write_text(json.dumps({"capture":True,"history_limit":300}))
            cfg=Config.load(root)
            self.assertEqual((cfg.capture,cfg.history_limit,cfg.theme,cfg.chronological),(True,300,"obsidian","asc"))
            cfg.theme="ocean";cfg.chronological="desc";cfg.save(root)
            self.assertEqual(Config.load(root).theme,"ocean")
            self.assertEqual(Config.load(root).chronological,"desc")

    def test_window_clipboard_sequence_counts_actual_repeats(self):
        with tempfile.TemporaryDirectory() as d:
            v=Vault(Path(d)/"test.sqlite3",os.urandom(32))
            try:
                h=ClipboardHistory(v,Config(capture=True))
                self.assertTrue(h.ingest("repeat",sequence=100))
                self.assertFalse(h.ingest("repeat",sequence=100))
                self.assertTrue(h.ingest("repeat",sequence=101))
                self.assertEqual([i.text for i in v.items(order="asc")],["repeat","repeat"])
                self.assertEqual(v.latest_clipboard_text(),"repeat")
                fresh=ClipboardHistory(v,Config(capture=True))
                fresh.last=v.latest_clipboard_text()
                self.assertFalse(fresh.ingest("repeat",sequence=102,initial=True))
                self.assertEqual(len(v.items()),2)
            finally: v.close()
