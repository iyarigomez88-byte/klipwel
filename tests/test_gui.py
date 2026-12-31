"""Controlled Qt tests use only isolated storage and no real clipboard data."""
import importlib.util
import os
import socket
import subprocess
import sys
import tempfile
import unittest

@unittest.skipUnless(importlib.util.find_spec("PySide6"),"Qt required")
class QtTests(unittest.TestCase):
    def run_isolated(self,source):
        env=os.environ.copy()
        env["QT_QPA_PLATFORM"]="offscreen"
        # Offscreen Qt may retain custom clipboard MIME data until shutdown;
        # explicitly release only this subprocess's isolated clipboard.
        wrapper = (
            "try:\n"
            "    exec(" + repr(source) + ")\n"
            "finally:\n"
            "    from PySide6.QtWidgets import QApplication\n"
            "    app = QApplication.instance()\n"
            "    if isinstance(app, QApplication): app.clipboard().clear()\n"
        )
        result=subprocess.run([sys.executable,"-c",wrapper],env=env,timeout=30,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+"\n"+result.stderr)

    def require_local_socket(self):
        # Report sandbox limitations as skips, not falsely successful IPC checks.
        if os.name != "nt":
            try:
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
                    with tempfile.TemporaryDirectory() as d:
                        sock.bind(os.path.join(d, "test.sock"))
                        sock.listen()
            except PermissionError as exc:
                self.skipTest("Local Unix sockets blocked: " + type(exc).__name__)

    def test_activation_ipc(self):
        self.require_local_socket()
        self.run_isolated("""
from pathlib import Path
import tempfile,sys,time,subprocess
from PySide6.QtCore import QCoreApplication
from quickvault.instance import server_name,start_server,request_show
app=QCoreApplication([])
with tempfile.TemporaryDirectory() as d:
    name=server_name(Path(d))
    calls=[]
    assert not request_show(name,50)
    server=start_server(name,lambda:calls.append(1),app)
    assert server is not None
    proc=subprocess.Popen([sys.executable,'-c','import sys; from quickvault.instance import request_show; sys.exit(0 if request_show(sys.argv[1]) else 2)',name])
    deadline=time.monotonic()+8
    while proc.poll() is None and time.monotonic()<deadline:
        app.processEvents();time.sleep(.01)
    if proc.poll() is None:
        proc.kill();proc.wait();raise RuntimeError('IPC timed out')
    assert proc.returncode==0,proc.returncode
    assert calls==[1],calls
    server.close()
""")

    def test_activation_waits_for_primary_startup(self):
        self.require_local_socket()
        self.run_isolated("""
from pathlib import Path
import tempfile,sys,time,subprocess
from PySide6.QtCore import QCoreApplication,QTimer
from quickvault.instance import server_name,start_server
app=QCoreApplication([])
with tempfile.TemporaryDirectory() as d:
    name=server_name(Path(d)); calls=[]; servers=[]
    QTimer.singleShot(650,lambda:servers.append(start_server(name,lambda:calls.append(1),app)))
    proc=subprocess.Popen([sys.executable,'-c','import sys; from quickvault.instance import request_show; sys.exit(0 if request_show(sys.argv[1]) else 2)',name])
    deadline=time.monotonic()+8
    while proc.poll() is None and time.monotonic()<deadline:
        app.processEvents();time.sleep(.01)
    if proc.poll() is None:
        proc.kill();proc.wait();raise RuntimeError('IPC timed out')
    assert proc.returncode==0,proc.returncode
    assert calls==[1],calls
    assert servers[0] is not None
    servers[0].close()
""")

    def test_visuals_filter_and_draft(self):
        self.run_isolated("""
from pathlib import Path
import os,tempfile
from PySide6.QtWidgets import QApplication,QLabel
from PySide6.QtCore import Qt
from quickvault.config import Config
from quickvault.storage import Vault
from quickvault.ui import Overlay
from quickvault.branding import Splash,icon
app=QApplication([])
assert not icon().isNull()
s=Splash()
assert not s.pixmap().isNull()
s.stage(50,'Prueba')
with tempfile.TemporaryDirectory() as d:
    root=Path(d);v=Vault(root/'vault.sqlite3',os.urandom(32))
    v.add('clipboard','Iyari Gómez');v.add('clipboard','https://example.com')
    ui=Overlay(root,Config(),v)
    assert ui.list.count()==2
    assert ui.list.item(0).data(Qt.ItemDataRole.UserRole).text=='Iyari Gómez'
    ui.editor.setPlainText('Mi borrador')
    ui.context.setCurrentIndex(ui.context.findData('link'))
    assert ui.list.count()==1
    assert ui.editor.toPlainText()=='Mi borrador'
    ui.theme.setCurrentIndex(ui.theme.findData('ocean'))
    assert ui.cfg.theme=='ocean'
    assert Config.load(root).theme=='ocean'
    assert any('Programa desarrollado por Iyari Gómez'==x.text() for x in ui.findChildren(QLabel))
    ui.show();app.processEvents()
    ui.list.grab() # exercise timeline delegate paint
    ui.hide();ui.deleteLater();app.processEvents();v.close()
""")

    def test_modal_stays_on_top_and_resists_toggle(self):
        self.run_isolated("""
from pathlib import Path
import os,tempfile
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt,QTimer
from quickvault.config import Config
from quickvault.storage import Vault
from quickvault.ui import Overlay
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    root=Path(d);v=Vault(root/'vault.sqlite3',os.urandom(32))
    ui=Overlay(root,Config(),v);ui.show();app.processEvents()
    results=[]
    def check():
        dlg=ui._modal_dialog
        try:
            results.append(bool(dlg and dlg.isVisible() and dlg.windowFlags() & Qt.WindowType.WindowStaysOnTopHint))
            ui.toggle()
            results.append(ui.isVisible() and dlg.isVisible())
            ui.hide_panel()
            results.append(ui.isVisible() and dlg.isVisible())
            ui.show_panel()
            results.append(ui.isVisible() and dlg.isVisible())
        finally:
            if dlg: dlg.reject()
    QTimer.singleShot(150,check)
    ui.settings()
    assert results==[True,True,True,True],results
    assert ui._modal_dialog is None
    results.clear()
    QTimer.singleShot(150,check)
    assert not ui.ask('Prueba','¿Continuar?')
    assert results==[True,True,True,True],results
    assert ui._modal_dialog is None
    ui.hide_panel();assert not ui.isVisible()
    v.close()
""")

    def test_automatic_capture_respects_pause_and_primes_once(self):
        self.run_isolated("""
from pathlib import Path
import os,tempfile
from PySide6.QtWidgets import QApplication
from quickvault.config import Config
from quickvault.storage import Vault
from quickvault.ui import Overlay
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    root=Path(d);v=Vault(root/'vault.sqlite3',os.urandom(32))
    ui=Overlay(root,Config(),v);ui.show()
    app.clipboard().setText('automatic-fixture-before-enable')
    app.processEvents()
    assert not v.items(), 'capture was paused'
    ui.capture.setChecked(True)
    app.processEvents()
    assert [i.text for i in v.items()]==['automatic-fixture-before-enable']
    ui.prime_clipboard()
    assert len(v.items())==1
    app.clipboard().setText('password=fixture-secret')
    app.processEvents()
    assert len(v.items())==1
    v.close()
""")

    def test_compact_wheel_favorites_repetition_and_rotation(self):
        self.run_isolated("""
from pathlib import Path
import os,tempfile
from PySide6.QtWidgets import QApplication,QPushButton,QLabel
from PySide6.QtCore import Qt
from quickvault.config import Config
from quickvault.storage import Vault
from quickvault.ui import Overlay,TimelineDelegate
from quickvault.quickpanel import QuickPanel
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    root=Path(d);v=Vault(root/'vault.sqlite3',os.urandom(32))
    first=v.add('clipboard','repeat');v.add('clipboard','another');last=v.add('clipboard','repeat')
    v.add('note','hidden note')
    manager=Overlay(root,Config(),v);quick=QuickPanel(manager,TimelineDelegate)
    quick.show_quick();app.processEvents()
    assert not manager.isVisible()
    assert quick.isVisible()
    assert quick.list.count()==3
    assert not quick.findChildren(QPushButton)
    assert quick.selected().id==last
    assert quick.list.item(2).data(int(Qt.ItemDataRole.UserRole)+2)==2
    color=quick.display_theme
    quick.navigate(120);assert quick.selected().text=='another'
    quick.navigate(-120);assert quick.selected().id==last
    quick.navigate(-120);assert quick.selected().id==first # circular selection
    quick.toggle_favorite()
    assert quick.selected().pinned
    quick.toggle_favorites_view();assert quick.list.count()==1
    quick.hide_quick();quick.show_quick();app.processEvents()
    assert quick.display_theme!=color
    assert quick.list.count()==3
    assert any('Programa desarrollado por Iyari Gómez'==x.text() for x in quick.findChildren(QLabel))
    quick.list.setCurrentRow(1);quick.commit()
    assert not quick.isVisible()
    assert app.clipboard().text()=='another'
    assert len(v.items("clipboard"))==3
    v.close()
""")

    def test_middle_wheel_middle_pastes_once_after_hide(self):
        self.run_isolated("""
from pathlib import Path
import os,tempfile
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from quickvault.config import Config
from quickvault.storage import Vault
from quickvault.ui import Overlay,TimelineDelegate
from quickvault.quickpanel import QuickPanel
from quickvault.wininput import Target
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    root=Path(d);v=Vault(root/'vault.sqlite3',os.urandom(32))
    v.add('clipboard','selected\\nmultiline');v.add('clipboard','latest')
    manager=Overlay(root,Config(),v);quick=QuickPanel(manager,TimelineDelegate)
    target=Target(100,99999)
    events=[]
    def paste(t):
        assert t==target
        assert not quick.isVisible()
        assert app.clipboard().text()=='selected\\nmultiline'
        events.append('paste')
        return True
    with patch('quickvault.quickpanel.valid_target',return_value=True), patch('quickvault.quickpanel.foreground',return_value=target), patch('quickvault.quickpanel.clipboard_sequence',return_value=42), patch('quickvault.quickpanel.is_terminal_target',return_value=False), patch('quickvault.quickpanel.paste_if_focused',side_effect=paste):
        quick.middle(target); assert quick.isVisible()
        quick.navigate(120); assert quick.selected().text=='selected\\nmultiline'
        quick.middle(target); assert not quick.isVisible() and quick.pending_paste
        quick.middle(target); assert not quick.isVisible() # debounce during paste
        QTest.qWait(160)
        assert events==['paste'] and not quick.pending_paste
        quick.middle(target); assert quick.isVisible()
        quick.hide_quick()
    v.close()
""")

    def test_middle_paste_safety_and_focus_retry(self):
        self.run_isolated("""
from pathlib import Path
import os,tempfile
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from quickvault.config import Config
from quickvault.storage import Vault
from quickvault.ui import Overlay,TimelineDelegate
from quickvault.quickpanel import QuickPanel
from quickvault.wininput import Target
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    root=Path(d);v=Vault(root/'vault.sqlite3',os.urandom(32))
    v.add('clipboard','original')
    manager=Overlay(root,Config(),v);quick=QuickPanel(manager,TimelineDelegate)
    target=Target(100,99999);own=Target(200,os.getpid());other=Target(300,99998)
    active=[own];calls=[];restore_calls=[]
    def restore(t):
        assert not quick.isVisible() and t==target
        restore_calls.append(t);active[0]=target;return True
    def paste(t):
        calls.append(t);return True
    with patch('quickvault.quickpanel.valid_target',return_value=True), patch('quickvault.quickpanel.foreground',side_effect=lambda:active[0]), patch('quickvault.quickpanel.clipboard_sequence',return_value=42), patch('quickvault.quickpanel.restore_target',side_effect=restore), patch('quickvault.quickpanel.paste_if_focused',side_effect=paste):
        quick.middle(target);quick.middle(target);QTest.qWait(180)
        assert calls==[target] and restore_calls==[target]
        assert not quick.pending_paste
        active[0]=other
        quick.middle(target);quick.middle(target);QTest.qWait(100)
        assert calls==[target] and not quick.pending_paste # other app never receives it
        active[0]=target
        quick.middle(target);quick.middle(target)
        manager.cb.setText('changed')
        QTest.qWait(100)
        assert calls==[target] and not quick.pending_paste
    v.close()
""")

    def test_terminal_multiline_copies_without_injection(self):
        self.run_isolated("""
from pathlib import Path
import os,tempfile
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from quickvault.config import Config
from quickvault.storage import Vault
from quickvault.ui import Overlay,TimelineDelegate
from quickvault.quickpanel import QuickPanel
from quickvault.wininput import Target
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    root=Path(d);v=Vault(root/'vault.sqlite3',os.urandom(32))
    v.add('clipboard','one\\ntwo')
    manager=Overlay(root,Config(),v);quick=QuickPanel(manager,TimelineDelegate)
    target=Target(100,99999)
    with patch('quickvault.quickpanel.valid_target',return_value=True), patch('quickvault.quickpanel.foreground',return_value=target), patch('quickvault.quickpanel.clipboard_sequence',return_value=42), patch('quickvault.quickpanel.is_terminal_target',return_value=True), patch('quickvault.quickpanel.paste_if_focused') as paste:
        quick.middle(target);quick.middle(target);QTest.qWait(100)
        assert not quick.isVisible() and not quick.pending_paste
        assert app.clipboard().text()=='one\\ntwo'
        paste.assert_not_called()
    v.close()
""")

    def test_own_clip_marker_does_not_swallow_identical_external_copy(self):
        self.run_isolated("""
import os,tempfile
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QMimeData
from unittest.mock import patch
from quickvault.config import Config
from quickvault.storage import Vault
from quickvault.ui import Overlay
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    root=Path(d);v=Vault(root/'vault.sqlite3',os.urandom(32))
    manager=Overlay(root,Config(capture=True),v)
    app.processEvents()
    seq=[100]
    with patch('quickvault.ui.clipboard_sequence',side_effect=lambda:seq[0]):
        manager.copy_to_clipboard('same'); app.processEvents()
        assert not v.items()
        seq[0]+=1
        manager.cb.setText('same'); app.processEvents()
        assert [i.text for i in v.items()]==['same']
        seq[0]+=1
        concealed=QMimeData()
        concealed.setText('hidden')
        concealed.setData('application/x-concealed',b'1')
        manager.cb.setMimeData(concealed);app.processEvents()
        assert [i.text for i in v.items()]==['same']
        manager.cb.clear()
    v.close()
""")

    def test_stale_selection_is_never_pasted(self):
        self.run_isolated("""
import os,tempfile
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from quickvault.config import Config
from quickvault.storage import Vault
from quickvault.ui import Overlay,TimelineDelegate
from quickvault.quickpanel import QuickPanel
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    root=Path(d);v=Vault(root/'vault.sqlite3',os.urandom(32))
    v.add('clipboard','other')
    selected=v.add('clipboard','deleted')
    manager=Overlay(root,Config(),v);quick=QuickPanel(manager,TimelineDelegate)
    manager.cb.setText('unchanged')
    quick.show_quick()
    assert quick.selected().id==selected
    v.delete(selected)
    with patch('quickvault.quickpanel.paste_if_focused') as paste:
        quick.commit()
        QTest.qWait(100)
        assert manager.cb.text()=='unchanged'
        assert quick.isVisible() and quick.selected() is None
        paste.assert_not_called()
    quick.navigate(120); assert quick.selected().text=='other'
    quick.hide_quick()
    v.close()
""")

    def test_refresh_error_clears_selection(self):
        self.run_isolated("""
import os,tempfile
from pathlib import Path
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from quickvault.config import Config
from quickvault.storage import Vault
from quickvault.ui import Overlay,TimelineDelegate
from quickvault.quickpanel import QuickPanel
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    root=Path(d);v=Vault(root/'vault.sqlite3',os.urandom(32))
    v.add('clipboard','stale')
    manager=Overlay(root,Config(),v);quick=QuickPanel(manager,TimelineDelegate)
    quick.show_quick()
    assert quick.selected()
    with patch.object(v,'items',side_effect=RuntimeError('fixture')):
        quick.refresh(preserve=True)
        assert quick.list.count()==0
        assert 'Error' in quick.status.text()
    quick.hide_quick()
    v.close()
""")

    def test_manager_note_create_search_copy_and_pin(self):
        self.run_isolated("""
from pathlib import Path
import os,tempfile
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from quickvault.config import Config
from quickvault.storage import Vault
from quickvault.ui import Overlay
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    root=Path(d);v=Vault(root/'vault.sqlite3',os.urandom(32))
    ui=Overlay(root,Config(),v)
    ui.new(); ui.editor.setPlainText('synthetic Klipwel note'); ui.save_note()
    assert len(v.items('note'))==1
    ui.search.setText('Klipwel')
    QTest.qWait(200)
    assert ui.list.count()==1
    ui.list.setCurrentRow(0)
    assert ui.editor.toPlainText()=='synthetic Klipwel note'
    ui.copy(); assert ui.cb.text()=='synthetic Klipwel note'
    ui.pin(); assert len(v.items(favorites=True))==1
    ui.toggle(); assert ui.isVisible()
    ui.toggle(); assert not ui.isVisible()
    v.close()
""")
