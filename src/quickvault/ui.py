"""Qt overlay and tray. Only the GUI thread accesses SQLite or Qt widgets."""
import time
import os
import threading
from datetime import datetime
from PySide6.QtCore import QObject, Qt, Signal, QTimer, QDate, QSize, QRect, QLockFile, QMimeData
from PySide6.QtGui import QAction, QCursor, QColor, QFont, QFontMetrics
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QComboBox, QListWidget, QListWidgetItem, QPushButton,
    QPlainTextEdit, QSystemTrayIcon, QMenu, QMessageBox, QCheckBox, QDateEdit,
    QDialog, QDialogButtonBox, QFormLayout, QSpinBox, QStyledItemDelegate, QStyle)
from .clipboard import ClipboardHistory
from .config import Config
from .security import load_key
from .storage import Vault
from .windows import MouseHook
from .context import classify, date_range, preview_text, LABELS, COLORS
from .themes import THEMES, stylesheet
from .branding import icon, Splash
from .instance import server_name, request_show, start_server
from . import __version__
from .wininput import clipboard_sequence

OWN_CLIP_FORMAT = "application/x-blackmamba-quickvault"

class Bridge(QObject):
    middle = Signal(object)
    error = Signal(str)
    backup_done = Signal(bool, str)
    wheel = Signal(int)

def label(text, object_name=None):
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    if object_name:
        widget.setObjectName(object_name)
    return widget

class TimelineDelegate(QStyledItemDelegate):
    """Draw a compact timeline row with metadata and multi-colored context tags."""
    def __init__(self, overlay):
        super().__init__(overlay)
        self.overlay = overlay

    def sizeHint(self, option, index):
        return QSize(360, 66 if getattr(self.overlay,"compact",False) else 72)

    def paint(self, p, option, index):
        item = index.data(Qt.ItemDataRole.UserRole)
        if item is None:
            return super().paint(p, option, index)
        tags = index.data(int(Qt.ItemDataRole.UserRole)+1) or ()
        theme=getattr(self.overlay,"display_theme",self.overlay.cfg.theme)
        _, bg, panel, button, border, fg, muted, accent, selected = THEMES[theme]
        r = option.rect
        p.save()
        if option.state & QStyle.StateFlag.State_Selected:
            p.fillRect(r, QColor(selected))
            p.fillRect(QRect(r.x(),r.y()+2,3,r.height()-4), QColor(accent))
        elif option.state & QStyle.StateFlag.State_MouseOver:
            p.fillRect(r, QColor(button))
        p.setPen(QColor(border))
        p.drawLine(r.left()+10,r.bottom(),r.right()-10,r.bottom())
        x, w = r.x()+11, max(10, r.width()-22)
        p.setFont(QFont("Segoe UI", 9))
        p.setPen(QColor(muted))
        timestamp = datetime.fromtimestamp(item.created).strftime("%d/%m/%Y  %H:%M:%S")
        metadata = timestamp + ("  ·  NOTA" if item.kind=="note" else "  ·  CLIP")
        if item.pinned:
            metadata += "  ·  ★"
        repetitions=index.data(int(Qt.ItemDataRole.UserRole)+2) or 1
        if repetitions > 1:
            metadata += f"  ·  ×{repetitions}"
        p.drawText(QRect(x,r.y()+3,w,19), int(Qt.AlignmentFlag.AlignVCenter), metadata)
        p.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        p.setPen(QColor(fg))
        preview = index.data(int(Qt.ItemDataRole.UserRole)+3) or preview_text(item.text)
        preview = QFontMetrics(p.font()).elidedText(preview, Qt.TextElideMode.ElideRight,w)
        p.drawText(QRect(x,r.y()+23,w,21), int(Qt.AlignmentFlag.AlignVCenter), preview)
        p.setFont(QFont("Segoe UI", 8))
        metrics = QFontMetrics(p.font())
        for tag in tags:
            word = LABELS.get(tag,tag)
            width = metrics.horizontalAdvance(word)+14
            if x+width > r.right()-8:
                break
            color = QColor(COLORS.get(tag, muted))
            fill = QColor(color)
            fill.setAlpha(45 if theme!="arctic" else 35)
            if theme=="arctic":
                color = color.darker(210)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(fill)
            p.drawRoundedRect(QRect(x,r.y()+47,width,18), 6, 6)
            p.setPen(color)
            p.drawText(QRect(x,r.y()+47,width,18),int(Qt.AlignmentFlag.AlignCenter),word)
            x += width+5
        p.restore()

class Overlay(QWidget):
    activity = Signal(str)
    history_changed = Signal()
    def __init__(self, root, config, vault):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.root, self.cfg, self.vault = root, config, vault
        self.history = ClipboardHistory(vault, config)
        self._clipboard_marker = os.urandom(16)
        self.current = None
        self._modal_dialog = None
        self.setWindowTitle("BlackMamba QuickVault")
        self.setWindowIcon(icon())
        self.resize(600, 700)
        self.setMinimumSize(350, 400)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14,12,14,10)
        layout.setSpacing(7)
        head = QHBoxLayout()
        mark = QLabel()
        mark.setPixmap(icon().pixmap(46,46))
        head.addWidget(mark)
        brandbox = QVBoxLayout(); brandbox.setSpacing(0)
        brandbox.addWidget(label("BLACKMAMBA", "subbrand"))
        brandbox.addWidget(label("QuickVault", "brand"))
        head.addLayout(brandbox,1)
        self.theme = QComboBox()
        for key, val in THEMES.items():
            self.theme.addItem(val[0],key)
        self.theme.setCurrentIndex(self.theme.findData(config.theme))
        self.theme.setToolTip("Tema de interfaz")
        head.addWidget(self.theme)
        settings = QPushButton("⚙")
        settings.setToolTip("Configurar retención del historial")
        settings.clicked.connect(self.settings)
        head.addWidget(settings)
        layout.addLayout(head)
        self.search = QLineEdit(); self.search.setPlaceholderText("Buscar texto en tu historial…")
        self.search.setClearButtonEnabled(True)
        layout.addWidget(self.search)
        row = QHBoxLayout()
        self.category = QComboBox()
        for caption, value in (("Todo", None),("Portapapeles","clipboard"),("Notas","note"),("Favoritos","favorite")):
            self.category.addItem(caption,value)
        row.addWidget(self.category,1)
        self.context = QComboBox()
        self.context.addItem("Todo contexto",None)
        for key, caption in LABELS.items():
            self.context.addItem(caption,key)
        row.addWidget(self.context,1)
        layout.addLayout(row)
        row = QHBoxLayout()
        self.date = QComboBox()
        for caption, key in (("Todas las fechas","all"),("Hoy","today"),("Últimos 7 días","7"),("Últimos 30 días","30"),("Fecha exacta","day")):
            self.date.addItem(caption,key)
        row.addWidget(self.date,1)
        self.day = QDateEdit(QDate.currentDate())
        self.day.setCalendarPopup(True); self.day.setDisplayFormat("dd/MM/yyyy")
        self.day.hide(); row.addWidget(self.day)
        self.order = QComboBox()
        self.order.addItem("Primero → último","asc")
        self.order.addItem("Último → primero","desc")
        self.order.setCurrentIndex(self.order.findData(config.chronological))
        row.addWidget(self.order,1)
        layout.addLayout(row)
        self.capture = QCheckBox("Registrar nuevo contenido del portapapeles")
        self.capture.setChecked(config.capture)
        layout.addWidget(self.capture)
        self.count = label("Historial", "muted"); layout.addWidget(self.count)
        self.list = QListWidget()
        self.list.setMouseTracking(True)
        self.list.setUniformItemSizes(True)
        self.list.setItemDelegate(TimelineDelegate(self))
        layout.addWidget(self.list, 3)
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("Selecciona una entrada o escribe una nota privada…")
        layout.addWidget(self.editor, 2)
        bar = QHBoxLayout()
        for text, action in (("Nueva", self.new),("Guardar nota", self.save_note),
                             ("Copiar",self.copy),("Fijar",self.pin),("Eliminar",self.delete)):
            btn = QPushButton(text)
            if text=="Guardar nota": btn.setObjectName("primary")
            btn.clicked.connect(action); bar.addWidget(btn)
        layout.addLayout(bar)
        self.status = label("Local · Cifrado · Captura configurable", "muted")
        self.status.setWordWrap(True); layout.addWidget(self.status)
        footer = QHBoxLayout()
        footer.addWidget(label(f"v{__version__}", "footer"))
        footer.addStretch()
        footer.addWidget(label("Programa desarrollado por Iyari Gómez", "footer"))
        footer.addStretch()
        layout.addLayout(footer)
        self.refresh_timer=QTimer(self); self.refresh_timer.setSingleShot(True)
        self.refresh_timer.timeout.connect(self.refresh)
        self.search.textChanged.connect(lambda: self.refresh_timer.start(140))
        self.category.currentIndexChanged.connect(self.refresh)
        self.context.currentIndexChanged.connect(self.refresh)
        self.date.currentIndexChanged.connect(self.change_date)
        self.day.dateChanged.connect(self.refresh)
        self.order.currentIndexChanged.connect(self.change_order)
        self.theme.currentIndexChanged.connect(self.change_theme)
        self.list.currentItemChanged.connect(self.select)
        self.capture.toggled.connect(self.set_capture)
        self.cb = QApplication.clipboard()
        self.cb.dataChanged.connect(self.clipboard_changed)
        if self.cfg.capture: QTimer.singleShot(0,self.prime_clipboard)
        self.apply_theme()
        self.refresh()

    def apply_theme(self):
        self.setStyleSheet(stylesheet(self.cfg.theme))
        self.list.viewport().update()

    def change_theme(self, *_):
        old = self.cfg.theme
        try:
            self.cfg.theme = self.theme.currentData(); self.cfg.save(self.root)
            self.apply_theme()
        except Exception:
            self.cfg.theme = old
            self.theme.blockSignals(True); self.theme.setCurrentIndex(self.theme.findData(old)); self.theme.blockSignals(False)
            self.status.setText("No se pudo guardar el tema.")

    def change_order(self, *_):
        old = self.cfg.chronological
        try:
            self.cfg.chronological = self.order.currentData()
            self.cfg.save(self.root)
        except Exception:
            self.cfg.chronological = old
            self.order.blockSignals(True); self.order.setCurrentIndex(self.order.findData(old)); self.order.blockSignals(False)
            self.status.setText("No se pudo guardar el orden.")
        self.refresh()

    def change_date(self, *_):
        self.day.setVisible(self.date.currentData()=="day")
        self.refresh()

    def bring_modal_forward(self):
        dialog=self._modal_dialog
        if dialog is None or not dialog.isVisible():
            return False
        dialog.raise_()
        dialog.activateWindow()
        return True

    def exec_modal(self, dialog):
        # The overlay is a topmost Qt.Tool. Match its z-order and never hide
        # its owner while a permission/confirmation dialog is open.
        if not self.isVisible():
            self.show_panel()
        previous=self._modal_dialog
        self._modal_dialog=dialog
        dialog.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        dialog.setWindowModality(Qt.WindowModality.WindowModal)
        dialog.adjustSize()
        screen=self.screen()
        if screen:
            available=screen.availableGeometry()
            center=self.frameGeometry().center()
            x=max(available.left(),min(center.x()-dialog.width()//2,available.right()-dialog.width()+1))
            y=max(available.top(),min(center.y()-dialog.height()//2,available.bottom()-dialog.height()+1))
            dialog.move(x,y)
        try:
            dialog.show()
            dialog.raise_()
            dialog.activateWindow()
            QTimer.singleShot(0,self.bring_modal_forward)
            return dialog.exec()
        finally:
            self._modal_dialog=previous

    def ask(self, title, message):
        # Use a Qt dialog rather than a Windows-native message box: native
        # confirmations can lose topmost ownership over a Qt.Tool overlay.
        dialog=QDialog(self)
        dialog.setWindowTitle(title)
        layout=QVBoxLayout(dialog)
        text=label(message)
        text.setWordWrap(True)
        text.setMinimumWidth(280)
        layout.addWidget(text)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Yes|QDialogButtonBox.StandardButton.No)
        buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject)
        buttons.button(QDialogButtonBox.StandardButton.No).setDefault(True)
        layout.addWidget(buttons)
        return self.exec_modal(dialog)==QDialog.DialogCode.Accepted

    def settings(self):
        dialog=QDialog(self); dialog.setWindowTitle("Retención de historial")
        form=QFormLayout(dialog)
        limit=QSpinBox(); limit.setRange(1,5000); limit.setValue(self.cfg.history_limit)
        days=QSpinBox(); days.setRange(1,365); days.setValue(self.cfg.retention_days)
        form.addRow("Máximo de clips no fijados", limit)
        form.addRow("Días de historial", days)
        hint=label("Las notas y favoritos nunca caducan por esta regla.")
        hint.setWordWrap(True); form.addRow(hint)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); form.addRow(buttons)
        if self.exec_modal(dialog)!=QDialog.DialogCode.Accepted:
            return
        old=(self.cfg.history_limit,self.cfg.retention_days)
        if (limit.value()<old[0] or days.value()<old[1]) and not self.ask(
            "Reducir retención","La nueva regla puede eliminar clips antiguos no fijados. ¿Continuar?"):
            return
        try:
            self.cfg.history_limit,self.cfg.retention_days=limit.value(),days.value()
            self.cfg.save(self.root)
        except Exception:
            self.cfg.history_limit,self.cfg.retention_days=old
            self.status.setText("No se pudo guardar la retención."); return
        try:
            self.vault.prune(self.cfg.history_limit,self.cfg.retention_days); self.refresh()
            self.status.setText("Retención actualizada.")
        except Exception:
            self.status.setText("Retención guardada; no se pudo aplicar aún.")

    def set_capture(self, value):
        try:
            self.cfg.capture = value; self.cfg.save(self.root)
            self.history.last = None
            self.history.last_sequence = None
            self.status.setText("Captura activa" if value else "Captura pausada")
            self.activity.emit("capture" if value else "paused")
            if value: QTimer.singleShot(0,self.prime_clipboard)
        except Exception:
            self.cfg.capture = False
            self.capture.blockSignals(True); self.capture.setChecked(False); self.capture.blockSignals(False)
            self.status.setText("No se pudo guardar configuración; captura pausada.")

    def prime_clipboard(self):
        # With explicit capture consent, capture the current text once.
        # Avoid duplicating the last stored clip on every activation.
        if not self.cfg.capture: return
        try:
            self.history.last=self.vault.latest_clipboard_text()
        except Exception:
            self.status.setText("No se pudo leer el último clip.")
            return
        self.clipboard_changed(initial=True)

    def clipboard_changed(self, initial=False):
        if not self.cfg.capture:
            return
        try:
            mime = self.cb.mimeData()
            if not mime or not mime.hasText():
                self.history.last = None
                self.history.last_sequence=clipboard_sequence()
                return
            seq=clipboard_sequence()
            if mime.hasFormat(OWN_CLIP_FORMAT) and bytes(mime.data(OWN_CLIP_FORMAT)) == self._clipboard_marker:
                self.history.last_sequence=seq
                return
            concealed = any("concealed" in f.lower() or "excludeclipboardcontentfrommonitorprocessing" in f.lower()
                            for f in mime.formats())
            # Do not read text from a concealed format. If the clipboard changed
            # during the read, wait for the next event instead of mixing versions.
            text = "" if concealed else mime.text()
            if seq is not None and clipboard_sequence() != seq:
                return
            recorded=self.history.ingest(text,concealed,sequence=seq,initial=initial)
            if recorded:
                if self.isVisible():
                    self.refresh_timer.start(90)
                    self.status.setText("Nuevo contenido cifrado y guardado.")
                self.activity.emit("capture")
                self.history_changed.emit()
        except Exception:
            self.status.setText("No se pudo registrar el portapapeles.")
            self.activity.emit("warning")

    def refresh(self, *_):
        try:
            cat=self.category.currentData()
            since,until=date_range(self.date.currentData(), self.day.date().toPython())
            order=self.cfg.chronological
            entries=self.vault.items(None if cat=="favorite" else cat,self.search.text(),cat=="favorite",
                                    order=order,context=self.context.currentData(),since=since,until=until)
            old_id=self.current.id if self.current else None
            scroll=self.list.verticalScrollBar()
            follow = scroll.value() >= scroll.maximum()-5 if order=="asc" else scroll.value() <= 5
            old_scroll=scroll.value()
            self.list.blockSignals(True)
            self.list.clear()
            selected=None
            for item in entries:
                tags=classify(item.text)
                preview=preview_text(item.text)
                stamp=datetime.fromtimestamp(item.created).strftime("%d/%m/%Y %H:%M:%S")
                row=QListWidgetItem(f"{stamp} · {', '.join(LABELS[t] for t in tags)}\n{preview}")
                row.setData(Qt.ItemDataRole.UserRole,item)
                row.setData(int(Qt.ItemDataRole.UserRole)+1,tags)
                row.setData(int(Qt.ItemDataRole.UserRole)+3,preview)
                self.list.addItem(row)
                if item.id==old_id:
                    selected=row
            if selected:
                self.list.setCurrentItem(selected)
            elif follow:
                if order=="asc": self.list.scrollToBottom()
                else: self.list.scrollToTop()
            else:
                scroll.setValue(old_scroll)
            self.count.setText(f"{len(entries)} registros · orden cronológico")
        except Exception:
            self.status.setText("Error al leer la bóveda; ejecuta Doctor.")
        finally:
            self.list.blockSignals(False)

    def dirty(self):
        if self.editor.isReadOnly():
            return False
        original=self.current.text if self.current and self.current.kind=="note" else ""
        return self.editor.toPlainText()!=original

    def confirm_discard(self):
        if not self.dirty(): return True
        return self.ask("Borrador sin guardar","¿Descartar la nota sin guardar?")

    def select(self, row, _old):
        if row is None: return
        item=row.data(Qt.ItemDataRole.UserRole)
        if self.current and item.id==self.current.id: return
        if not self.confirm_discard():
            self.list.blockSignals(True)
            self.list.clearSelection()
            if _old: self.list.setCurrentItem(_old)
            else: self.list.setCurrentRow(-1)
            self.list.blockSignals(False)
            return
        self.current = item
        self.editor.setPlainText(item.text)
        self.editor.setReadOnly(item.kind == "clipboard")

    def reset_editor(self):
        self.list.blockSignals(True); self.list.clearSelection(); self.list.setCurrentRow(-1); self.list.blockSignals(False)
        self.current = None
        self.editor.setReadOnly(False); self.editor.clear(); self.editor.setFocus()

    def new(self):
        if self.confirm_discard(): self.reset_editor()

    def save_note(self):
        text = self.editor.toPlainText()
        if len(text) > self.cfg.max_chars or not text.strip():
            self.status.setText("Nota vacía o demasiado larga."); return
        try:
            if self.current and self.current.kind == "note":
                self.vault.edit_note(self.current.id,text)
            else:
                self.vault.add("note",text)
            self.reset_editor(); self.refresh(); self.history_changed.emit(); self.status.setText("Nota cifrada guardada.")
        except Exception:
            self.status.setText("No se pudo guardar la nota.")

    def copy_to_clipboard(self, text):
        """Mark our own writes so external copies of identical text still count."""
        mime = QMimeData()
        mime.setText(text)
        mime.setData(OWN_CLIP_FORMAT, self._clipboard_marker)
        self.cb.setMimeData(mime)

    def copy(self):
        text = self.editor.toPlainText()
        if text:
            try:
                self.copy_to_clipboard(text)
                self.status.setText("Copiado. Usa Ctrl+V en tu aplicación.")
            except Exception:
                self.status.setText("No se pudo actualizar el portapapeles.")

    def pin(self):
        if not self.current: return
        try:
            from dataclasses import replace
            new_state = not self.current.pinned
            self.vault.pin(self.current.id,new_state)
            self.current=replace(self.current,pinned=new_state)
            self.refresh()
            self.history_changed.emit(); self.status.setText("Favorito actualizado.")
        except Exception: self.status.setText("No se pudo actualizar favorito.")

    def delete(self):
        if self.current and self.ask("Eliminar","¿Eliminar esta entrada?"):
            try:
                self.vault.delete(self.current.id); self.reset_editor(); self.refresh(); self.history_changed.emit()
            except Exception: self.status.setText("No se pudo eliminar.")

    def clear_history(self):
        if self.ask("Limpiar historial","¿Eliminar historial no fijado? Las notas y favoritos se conservan."):
            self.vault.clear_history(); self.history.last=None
            if self.current and self.current.kind=="clipboard" and not self.current.pinned:
                self.reset_editor()
            self.refresh(); self.history_changed.emit()

    def show_panel(self):
        if self.bring_modal_forward():
            return
        if not self.isVisible():
            self.refresh()
            pos = QCursor.pos()
            from PySide6.QtGui import QGuiApplication
            screen = QGuiApplication.screenAt(pos) or QGuiApplication.primaryScreen()
            rect = screen.availableGeometry()
            self.resize(min(600,rect.width()),min(700,rect.height()))
            x = max(rect.left(), min(pos.x()+10,rect.right()-self.width()+1))
            y = max(rect.top(), min(pos.y()+10,rect.bottom()-self.height()+1))
            self.move(x,y)
        self.show(); self.raise_(); self.activateWindow()
        if self.dirty(): self.editor.setFocus()
        else: self.search.setFocus()

    def hide_panel(self):
        if not self.bring_modal_forward():
            self.hide()

    def toggle(self):
        if self.bring_modal_forward():
            return
        if self.isVisible():
            self.hide_panel()
        else:
            self.show_panel()

    def closeEvent(self,event):
        event.ignore(); self.hide_panel()

    def keyPressEvent(self,event):
        if event.key()==Qt.Key.Key_Escape:
            self.hide_panel()
        else: super().keyPressEvent(event)

def run(root):
    app = QApplication([])
    app.setApplicationName("BlackMamba QuickVault")
    app.setWindowIcon(icon())
    app.setQuitOnLastWindowClosed(False)
    root.mkdir(parents=True,exist_ok=True)
    lock = QLockFile(str(root/"instance.lock"))
    name = server_name(root)
    if not lock.tryLock(0):
        if request_show(name):
            return 0
        QMessageBox.information(None,"QuickVault","QuickVault está abierto, pero no respondió. Ábrelo desde el icono junto al reloj o usa Salir y vuelve a iniciar.")
        return 1
    vault = None
    hook = None
    server = None
    splash = None
    try:
        splash=Splash(); splash.show(); splash.stage(10,"Cargando configuración")
        started=time.monotonic()
        cfg = Config.load(root)
        splash.stage(30,"Protegiendo bóveda")
        vault = Vault(root/"vault.sqlite3",load_key(root))
        # Opening does not prune existing clips; configured retention is enforced on new captures and hourly.
        splash.stage(52,"Preparando historial")
        ui = Overlay(root,cfg,vault)
        from .quickpanel import QuickPanel
        quick = QuickPanel(ui,TimelineDelegate)
        splash.stage(75,"Configurando acceso local")
        tray = QSystemTrayIcon(icon(),app)
        tray.setToolTip("BlackMamba QuickVault")
        menu = QMenu()
        def add(text, callback):
            action = QAction(text,menu); action.triggered.connect(callback); menu.addAction(action)
            return action
        add("Abrir historial rápido",lambda: quick.show_quick())
        add("Gestor y configuración",quick.open_manager)
        add("Ocultar panel",quick.hide_quick)
        add("Limpiar historial",lambda: (quick.hide_quick(),ui.clear_history()))
        def quit_app():
            if ui.bring_modal_forward(): return
            if quick.pending_paste: return
            if backup_running:
                tray.showMessage("QuickVault","Espera a que termine el respaldo cifrado.")
                return
            if ui.dirty():
                ui.show_panel()
                if not ui.confirm_discard(): return
            quick.hide_quick()
            app.quit()
        backup_running=False
        backup_action=None
        def begin_backup():
            nonlocal backup_running
            if backup_running: return
            backup_running=True
            backup_action.setEnabled(False)
            ui.status.setText("Creando respaldo cifrado local…")
            def worker():
                try:
                    from .backup import create_backup
                    result=create_backup(root)
                    bridge.backup_done.emit(True,str(result))
                except Exception as exc:
                    bridge.backup_done.emit(False,type(exc).__name__)
            threading.Thread(target=worker,daemon=True).start()
        def open_backups():
            from .backup import backup_directory
            from PySide6.QtCore import QUrl
            from PySide6.QtGui import QDesktopServices
            folder=backup_directory(root)
            folder.mkdir(parents=True,exist_ok=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
        backup_action=add("Crear respaldo cifrado",begin_backup)
        add("Abrir carpeta de respaldos",open_backups)
        add("Salir",quit_app)
        tray.setContextMenu(menu)
        tray.activated.connect(lambda reason: quick.show_quick() if reason==QSystemTrayIcon.ActivationReason.Trigger else None)
        tray.show()
        server=start_server(name,quick.show_quick,app)
        if server is None:
            tray.showMessage("QuickVault","No se pudo activar el acceso por segunda instancia; usa la bandeja.")
        bridge = Bridge()
        def backup_done(ok, detail):
            nonlocal backup_running
            backup_running=False
            backup_action.setEnabled(True)
            ui.status.setText("Respaldo cifrado verificado." if ok else "No se pudo crear el respaldo: "+detail)
            tray.showMessage("QuickVault", "Respaldo verificado. Abre la carpeta desde el menú." if ok else "Respaldo fallido: "+detail)
        bridge.backup_done.connect(backup_done, Qt.ConnectionType.QueuedConnection)
        bridge.middle.connect(quick.middle, Qt.ConnectionType.QueuedConnection)
        bridge.wheel.connect(quick.navigate, Qt.ConnectionType.QueuedConnection)
        bridge.error.connect(lambda msg: tray.showMessage("QuickVault",msg), Qt.ConnectionType.QueuedConnection)
        quick.notice.connect(lambda msg: tray.showMessage("QuickVault",msg))
        hook = MouseHook(bridge.middle.emit,bridge.error.emit,cfg.consume_middle,bridge.wheel.emit)
        quick.visibility_changed.connect(hook.set_wheel_capture)
        hook.start()
        timer = QTimer()
        def prune():
            try:
                vault.prune(cfg.history_limit,cfg.retention_days)
                ui.history_changed.emit()
            except Exception: ui.status.setText("No se pudo aplicar retención.")
        timer.timeout.connect(prune); timer.start(3600000)
        splash.stage(100,"Listo")
        def finish():
            # Start resident, not with a target-less selector already open.
            splash.close()
        QTimer.singleShot(max(0,round((1.4-(time.monotonic()-started))*1000)),finish)
        return app.exec()
    except Exception as exc:
        if splash: splash.close()
        QMessageBox.critical(None,"QuickVault","No se pudo iniciar. Ejecuta quickvault doctor. ("+type(exc).__name__+")")
        return 1
    finally:
        if server: server.close()
        if hook: hook.stop()
        if vault: vault.close()
        lock.unlock()
