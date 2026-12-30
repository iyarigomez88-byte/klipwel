"""Qt overlay and tray. Only the GUI thread accesses SQLite or Qt widgets."""
import ctypes
import time
from PySide6.QtCore import QObject, Qt, Signal, QTimer
from PySide6.QtGui import QAction, QCursor, QIcon, QPixmap, QColor, QPainter, QGuiApplication
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QComboBox, QListWidget, QListWidgetItem, QPushButton,
    QPlainTextEdit, QSystemTrayIcon, QMenu, QMessageBox, QCheckBox)
from .clipboard import ClipboardHistory
from .config import Config
from .security import load_key
from .storage import Vault
from .windows import MouseHook

class Bridge(QObject):
    middle = Signal()
    error = Signal(str)

STYLE = """
QWidget { background: #11171c; color: #e5e9ed; font-size: 13px; }
QLabel#brand { color: #55e3b3; font-size: 18px; font-weight: bold; }
QLineEdit,QPlainTextEdit,QListWidget,QComboBox { background: #1b242c; border: 1px solid #34424b; border-radius: 5px; padding: 7px; }
QPushButton { background: #263741; border: 1px solid #40525e; border-radius: 5px; padding: 7px; }
QPushButton:hover,QListWidget::item:selected { background: #24594e; }
QListWidget::item { padding: 5px; }
"""
def icon():
    pix = QPixmap(64,64); pix.fill(QColor("#11171c"))
    p = QPainter(pix); p.setPen(QColor("#55e3b3"))
    f = p.font(); f.setPixelSize(42); f.setBold(True); p.setFont(f)
    p.drawText(pix.rect(), Qt.AlignmentFlag.AlignCenter, "K"); p.end()
    return QIcon(pix)

class Overlay(QWidget):
    def __init__(self, root, config, vault):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.root, self.cfg, self.vault = root, config, vault
        self.history = ClipboardHistory(vault, config)
        self.own_copy = None
        self.current = None
        self.setWindowTitle("Klipwel")
        self.setStyleSheet(STYLE)
        self.resize(480, 580)
        layout = QVBoxLayout(self)
        brand = QLabel("KLIPWEL  /  BLACKMAMBA"); brand.setObjectName("brand")
        layout.addWidget(brand)
        self.search = QLineEdit(); self.search.setPlaceholderText("Buscar en la bóveda…")
        layout.addWidget(self.search)
        self.category = QComboBox()
        for cat in ("Todo","Portapapeles","Notas","Favoritos"):
            self.category.addItem(cat)
        layout.addWidget(self.category)
        self.capture = QCheckBox("Registrar nuevo contenido del portapapeles")
        self.capture.setChecked(config.capture); layout.addWidget(self.capture)
        self.list = QListWidget(); layout.addWidget(self.list, 2)
        self.editor = QPlainTextEdit(); self.editor.setPlaceholderText("Selecciona una entrada o escribe una nota…")
        layout.addWidget(self.editor, 1)
        bar = QHBoxLayout()
        for label, action in (("Nueva", self.new), ("Guardar nota", self.save_note),
                              ("Copiar",self.copy), ("Fijar",self.pin), ("Eliminar",self.delete)):
            btn = QPushButton(label); btn.clicked.connect(action); bar.addWidget(btn)
        layout.addLayout(bar)
        self.status = QLabel("Local · Cifrado · Captura configurable"); self.status.setWordWrap(True); layout.addWidget(self.status)
        self.search.textChanged.connect(self.refresh)
        self.category.currentIndexChanged.connect(self.refresh)
        self.list.currentItemChanged.connect(self.select)
        self.capture.toggled.connect(self.set_capture)
        self.cb = QApplication.clipboard()
        self.cb.dataChanged.connect(self.clipboard_changed)
        self.refresh()

    def set_capture(self, value):
        try:
            self.cfg.capture = value; self.cfg.save(self.root)
            self.history.last = None
            self.status.setText("Captura activa" if value else "Captura pausada")
        except Exception:
            self.cfg.capture = False
            self.capture.blockSignals(True); self.capture.setChecked(False); self.capture.blockSignals(False)
            self.status.setText("No se pudo guardar configuración; captura pausada.")

    def clipboard_changed(self):
        try:
            mime = self.cb.mimeData()
            if not mime or not mime.hasText():
                self.history.last = None
                return
            text = mime.text()
            concealed = any("concealed" in f.lower() or "excludeclipboardcontentfrommonitorprocessing" in f.lower()
                            for f in mime.formats())
            if self.own_copy and self.own_copy[0] == text and time.monotonic() < self.own_copy[1]:
                self.own_copy = None
                return
            self.own_copy = None
            if self.history.ingest(text, concealed) and self.isVisible():
                # Do not overwrite an in-progress note draft when copies arrive.
                self.status.setText("Nuevo contenido guardado. Reabre o busca para actualizar la lista.")
        except Exception:
            self.status.setText("No se pudo registrar el portapapeles.")

    def refresh(self, *_):
        try:
            idx = self.category.currentIndex()
            entries = self.vault.items({1:"clipboard",2:"note"}.get(idx), self.search.text(), idx==3)
            self.list.blockSignals(True)
            self.list.clear()
            for item in entries:
                clean = " ".join(item.text.split())[:100]
                prefix = ("★ " if item.pinned else "") + ("NOTA · " if item.kind=="note" else "CLIP · ")
                row = QListWidgetItem(prefix+clean)
                row.setData(Qt.ItemDataRole.UserRole, item)
                self.list.addItem(row)
            self.list.blockSignals(False)
        except Exception:
            self.list.blockSignals(False)
            self.status.setText("Error al leer la bóveda; ejecuta Doctor.")

    def select(self, row, _old):
        if row is None: return
        self.current = row.data(Qt.ItemDataRole.UserRole)
        self.editor.setPlainText(self.current.text)
        self.editor.setReadOnly(self.current.kind == "clipboard")

    def new(self):
        self.list.clearSelection(); self.current = None
        self.editor.setReadOnly(False); self.editor.clear(); self.editor.setFocus()

    def save_note(self):
        text = self.editor.toPlainText()
        if len(text) > self.cfg.max_chars or not text.strip():
            self.status.setText("Nota vacía o demasiado larga."); return
        try:
            if self.current and self.current.kind == "note":
                self.vault.edit_note(self.current.id,text)
            else:
                self.vault.add("note",text)
            self.new(); self.refresh(); self.status.setText("Nota cifrada guardada.")
        except Exception:
            self.status.setText("No se pudo guardar la nota.")

    def copy(self):
        text = self.editor.toPlainText()
        if text:
            self.own_copy = (text, time.monotonic()+1)
            self.cb.setText(text); self.status.setText("Copiado. Usa Ctrl+V en tu aplicación.")

    def pin(self):
        if not self.current: return
        try:
            self.vault.pin(self.current.id,not self.current.pinned)
            self.new(); self.refresh()
        except Exception: self.status.setText("No se pudo actualizar favorito.")

    def delete(self):
        if self.current and QMessageBox.question(self,"Eliminar","¿Eliminar esta entrada?")==QMessageBox.StandardButton.Yes:
            try:
                self.vault.delete(self.current.id); self.new(); self.refresh()
            except Exception: self.status.setText("No se pudo eliminar.")

    def clear_history(self):
        if QMessageBox.question(self,"Limpiar historial","¿Eliminar historial no fijado? Las notas y favoritos se conservan.")==QMessageBox.StandardButton.Yes:
            self.vault.clear_history(); self.history.last=None; self.new(); self.refresh()

    def toggle(self):
        if self.isVisible():
            self.hide(); return
        self.refresh()
        pos = QCursor.pos()
        screen = QGuiApplication.screenAt(pos) or QGuiApplication.primaryScreen()
        rect = screen.availableGeometry()
        self.resize(min(480,rect.width()),min(580,rect.height()))
        x = max(rect.left(), min(pos.x()+10,rect.right()-self.width()+1))
        y = max(rect.top(), min(pos.y()+10,rect.bottom()-self.height()+1))
        self.move(x,y); self.show(); self.raise_(); self.activateWindow(); self.search.setFocus()

    def closeEvent(self,event):
        event.ignore(); self.hide()

    def keyPressEvent(self,event):
        if event.key()==Qt.Key.Key_Escape:
            self.hide()
        else: super().keyPressEvent(event)

def run(root):
    from PySide6.QtCore import QLockFile
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    root.mkdir(parents=True,exist_ok=True)
    lock = QLockFile(str(root/"instance.lock"))
    if not lock.tryLock(0):
        QMessageBox.information(None,"Klipwel","Ya hay una instancia activa o el bloqueo no está disponible.")
        return 1
    vault = None
    hook = None
    try:
        cfg = Config.load(root)
        vault = Vault(root/"vault.sqlite3",load_key(root))
        vault.prune(cfg.history_limit,cfg.retention_days)
        ui = Overlay(root,cfg,vault)
        tray = QSystemTrayIcon(icon(),app)
        tray.setToolTip("Klipwel")
        menu = QMenu()
        def add(label, callback):
            action = QAction(label,menu); action.triggered.connect(callback); menu.addAction(action)
            return action
        add("Abrir / ocultar",ui.toggle)
        add("Limpiar historial",ui.clear_history)
        add("Salir",app.quit)
        tray.setContextMenu(menu)
        tray.activated.connect(lambda reason: ui.toggle() if reason==QSystemTrayIcon.ActivationReason.Trigger else None)
        tray.show()
        bridge = Bridge()
        bridge.middle.connect(ui.toggle, Qt.ConnectionType.QueuedConnection)
        bridge.error.connect(lambda msg: tray.showMessage("Klipwel",msg), Qt.ConnectionType.QueuedConnection)
        hook = MouseHook(bridge.middle.emit,bridge.error.emit,cfg.consume_middle)
        hook.start()
        timer = QTimer()
        def prune():
            try: vault.prune(cfg.history_limit,cfg.retention_days)
            except Exception: ui.status.setText("No se pudo aplicar retención.")
        timer.timeout.connect(prune); timer.start(3600000)
        ui.toggle()
        return app.exec()
    except Exception as exc:
        QMessageBox.critical(None,"Klipwel","No se pudo iniciar. Ejecuta quickvault doctor. ("+type(exc).__name__+")")
        return 1
    finally:
        if hook: hook.stop()
        if vault: vault.close()
        lock.unlock()
