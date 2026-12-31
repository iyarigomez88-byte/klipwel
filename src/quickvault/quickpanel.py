"""Compact, no-button wheel selector. The management panel remains separate."""
import math
import os
import time
from collections import Counter
from datetime import datetime
from PySide6.QtCore import Qt,QTimer,Signal,QRect,QEvent
from PySide6.QtGui import QColor,QPainter,QKeySequence,QShortcut,QCursor,QGuiApplication
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QListWidget,QListWidgetItem,QMenu
from .context import classify,preview_text,LABELS,COLORS
from .themes import THEMES,stylesheet
from .branding import icon
from .wininput import foreground,restore_target,paste_if_focused,valid_target,is_terminal_target,clipboard_sequence

class ActivityMeter(QWidget):
    """Small event-driven activity bars; no audio signal is sampled."""
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setFixedSize(48,20)
        self.level=0.07
        self.color=QColor("#64748b")
        self.clock=0
        self.timer=QTimer(self);self.timer.setInterval(45);self.timer.timeout.connect(self.tick)
    def pulse(self,color,strength=1):
        self.color=QColor(color);self.level=min(1.0,max(self.level,strength));self.clock+=1
        self.update()
        if self.isVisible() and not self.timer.isActive(): self.timer.start()
    def tick(self):
        self.clock+=1;self.level*=0.87
        if self.level<0.08:
            self.level=0.07;self.timer.stop()
        self.update()
    def paintEvent(self,event):
        p=QPainter(self);p.setPen(Qt.PenStyle.NoPen)
        for i in range(9):
            envelope=0.25+0.75*abs(math.sin((i+self.clock)*0.55))
            h=max(2,int(18*self.level*envelope))
            color=QColor(self.color);color.setAlpha(110+int(self.level*145))
            p.setBrush(color);p.drawRoundedRect(QRect(i*5,19-h,3,h),1,1)
        p.end()
    def hideEvent(self,event):
        self.timer.stop();super().hideEvent(event)

class QuickPanel(QWidget):
    visibility_changed=Signal(bool)
    notice=Signal(str)
    def __init__(self,manager,delegate_factory):
        super().__init__(None,Qt.WindowType.Tool|Qt.WindowType.WindowStaysOnTopHint|Qt.WindowType.FramelessWindowHint)
        self.manager=manager;self.cfg=manager.cfg;self.root=manager.root;self.vault=manager.vault
        self.compact=True;self.display_theme=self.cfg.quick_theme
        self.target=None;self.wheel_remainder=0;self.menu_open=False
        self.pending_paste=False
        self.favorites=False
        self._needs_choice=False
        self.setWindowTitle("BlackMamba QuickVault · Historial")
        self.setWindowIcon(icon());self.resize(410,330);self.setMinimumSize(300,245)
        layout=QVBoxLayout(self);layout.setContentsMargins(10,8,10,6);layout.setSpacing(3)
        head=QHBoxLayout();mark=QLabel();mark.setPixmap(icon().pixmap(28,28));head.addWidget(mark)
        brand=QLabel("BLACKMAMBA  /  QUICKVAULT");brand.setObjectName("subbrand");head.addWidget(brand,1)
        self.led=QLabel("●");self.led.setFixedWidth(14);head.addWidget(self.led)
        self.meter=ActivityMeter(self);head.addWidget(self.meter)
        self.counter=QLabel("0/0");self.counter.setObjectName("muted");head.addWidget(self.counter)
        layout.addLayout(head)
        self.list=QListWidget();self.list.setUniformItemSizes(True);self.list.setMouseTracking(True)
        self.list.setItemDelegate(delegate_factory(self));self.list.installEventFilter(self);self.list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list.viewport().installEventFilter(self)
        self.list.customContextMenuRequested.connect(self.context_menu)
        self.list.itemClicked.connect(self.choose_item)
        self.list.itemDoubleClicked.connect(lambda row: (self.choose_item(row), self.commit()))
        self.list.currentItemChanged.connect(self.selection_changed)
        layout.addWidget(self.list,1)
        footer=QHBoxLayout()
        self.status=QLabel("Gira y pulsa la rueda");self.status.setObjectName("footer");footer.addWidget(self.status)
        footer.addStretch(1)
        signature=QLabel("Programa desarrollado por Iyari Gómez");signature.setObjectName("footer");footer.addWidget(signature)
        layout.addLayout(footer)
        self.setStyleSheet(stylesheet(self.display_theme))
        self.shortcut("Return",self.commit);self.shortcut("Enter",self.commit)
        self.shortcut("Escape",self.hide_quick);self.shortcut("Ctrl+D",self.toggle_favorite)
        self.shortcut("Ctrl+F",self.toggle_favorites_view)
        self.shortcut("Ctrl+N",self.open_manager)
        self.refresh_timer = QTimer(self)
        self.refresh_timer.setSingleShot(True)
        self.refresh_timer.timeout.connect(self.refresh_visible)
        self.manager.history_changed.connect(self.on_history_changed)
        self.manager.activity.connect(self.on_activity)
        self.set_led("#34d399" if self.cfg.capture else "#64748b",0.15)

    def shortcut(self,key,fn):
        obj=QShortcut(QKeySequence(key),self);obj.activated.connect(fn)

    def set_led(self,color,pulse=0.3):
        self.led.setStyleSheet("color:"+color+";font-size:14px;background:transparent;")
        self.meter.pulse(color,pulse)

    def on_activity(self,state):
        color={"capture":"#34d399","paused":"#64748b","warning":"#fb923c"}.get(state,"#60a5fa")
        self.set_led(color,0.95)

    def on_history_changed(self):
        if self.isVisible() and not self.refresh_timer.isActive():
            self.refresh_timer.start(80)

    def refresh_visible(self):
        if self.isVisible() and not self.pending_paste:
            self.refresh(preserve=True)

    def refresh(self,preserve=False):
        old=self.selected()
        old_id=old.id if preserve and old else None
        failed=False
        self.list.setUpdatesEnabled(False)
        try:
            rows=self.vault.items("clipboard",order=self.cfg.chronological)
            counts=Counter(x.text for x in rows)
            if self.favorites: rows=[x for x in rows if x.pinned]
            self.list.blockSignals(True);self.list.clear()
            selected=-1
            for i,item in enumerate(rows):
                tags=classify(item.text)
                stamp=datetime.fromtimestamp(item.created).strftime("%d/%m/%Y %H:%M:%S")
                preview=preview_text(item.text)
                widget=QListWidgetItem(f"{stamp} · {', '.join(LABELS[t] for t in tags)}\n{preview}")
                widget.setData(Qt.ItemDataRole.UserRole,item)
                widget.setData(int(Qt.ItemDataRole.UserRole)+1,tags)
                widget.setData(int(Qt.ItemDataRole.UserRole)+2,counts[item.text])
                widget.setData(int(Qt.ItemDataRole.UserRole)+3,preview)
                self.list.addItem(widget)
                if item.id==old_id: selected=i
            if selected < 0 and old_id:
                self._needs_choice=True
            if rows:
                if selected<0 and not self._needs_choice:
                    selected=len(rows)-1 if self.cfg.chronological=="asc" else 0
                self.list.setCurrentRow(selected)
                if selected >= 0:
                    self.list.scrollToItem(self.list.currentItem(),QListWidget.ScrollHint.EnsureVisible)
        except Exception:
            failed=True
            self._needs_choice=True
            self.list.blockSignals(True)
            self.list.clear()
            self.set_led("#fb923c",1)
        finally:
            self.list.blockSignals(False)
            self.list.setUpdatesEnabled(True)
        if failed:
            self.status.setText("Error de historial · ejecuta Doctor")
        elif not self.list.count():
            self.status.setText("Sin favoritos" if self.favorites else ("Copia texto para empezar" if self.cfg.capture else "Captura pausada"))
        elif self._needs_choice or self.list.currentRow() < 0:
            self.status.setText("Selección caducó · gira la rueda")
        else:
            self.status.setText("Gira y pulsa la rueda" if not self.favorites else "Favoritos · Ctrl+F: todo")
        self.selection_changed(self.list.currentItem(),None)

    def selected(self):
        if self._needs_choice:
            return None
        row=self.list.currentItem()
        return row.data(Qt.ItemDataRole.UserRole) if row else None

    def choose_item(self, row):
        self._needs_choice=False
        self.list.setCurrentItem(row)
        self.status.setText("Gira y pulsa la rueda" if not self.favorites else "Favoritos · Ctrl+F: todo")
        self.selection_changed(row,None)

    def selection_changed(self,row,_old):
        n=self.list.count();i=-1 if self._needs_choice else self.list.currentRow()
        self.counter.setText(f"{i+1 if i>=0 else 0}/{n}")
        item=self.selected()
        if item:
            tags=row.data(int(Qt.ItemDataRole.UserRole)+1) if row else classify(item.text)
            self.set_led("#c084fc" if item.pinned else COLORS.get(tags[0],"#60a5fa"),0.6)

    def cycle_theme(self):
        keys=list(THEMES)
        self.display_theme=keys[(keys.index(self.cfg.quick_theme)+1)%len(keys)]
        self.cfg.quick_theme=self.display_theme
        try: self.cfg.save(self.root)
        except Exception: pass
        self.setStyleSheet(stylesheet(self.display_theme))

    def show_quick(self,target=None):
        if self.manager.bring_modal_forward(): return
        if self.pending_paste: return
        if self.isVisible():
            self.raise_();return
        self.manager.hide_panel()
        self.target=target
        self.favorites=False;self.wheel_remainder=0;self._needs_choice=False
        self.cycle_theme()
        self.refresh()
        pos=QCursor.pos()
        screen=QGuiApplication.screenAt(pos) or QGuiApplication.primaryScreen()
        if screen:
            rect=screen.availableGeometry()
            self.resize(min(410,rect.width()),min(330,rect.height()))
            x=max(rect.left(),min(pos.x()+8,rect.right()-self.width()+1))
            y=max(rect.top(),min(pos.y()+8,rect.bottom()-self.height()+1))
            self.move(x,y)
        # Preserve the insertion caret in the source app. The global mouse hook
        # drives selection even while the selector is not the foreground window.
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, bool(target))
        self.show();self.raise_()
        if not target:
            self.activateWindow();self.list.setFocus()
        self.visibility_changed.emit(True)

    def middle(self,target=None):
        if self.manager.bring_modal_forward(): return
        if self.pending_paste or self.menu_open: return
        if self.isVisible():
            if self.list.count(): self.commit()
            else: self.hide_quick()
        else:
            # The hook captured this target at button-down; never replace a
            # missing origin with whatever app happens to be active later.
            self.show_quick(target)

    def navigate(self,delta):
        if not self.isVisible() or self.menu_open or self.pending_paste: return
        n=self.list.count()
        if not n: return
        self.wheel_remainder+=delta
        steps=int(self.wheel_remainder/120)
        if not steps: return
        self.wheel_remainder-=steps*120
        current = -1 if self._needs_choice else self.list.currentRow()
        if current < 0:
            # A removed selection must be consciously replaced by a wheel step.
            idx = n-1 if steps > 0 else 0
        else:
            idx=(current-steps)%n
        self._needs_choice=False
        self.list.setCurrentRow(idx)
        self.choose_item(self.list.currentItem())
        self.list.scrollToItem(self.list.currentItem(),QListWidget.ScrollHint.EnsureVisible)
        self.set_led("#60a5fa",1)

    def eventFilter(self,source,event):
        if source in (self.list,self.list.viewport()) and event.type()==QEvent.Type.Wheel:
            self.navigate(event.angleDelta().y());event.accept();return True
        return super().eventFilter(source,event)

    def wheelEvent(self,event):
        # Fallback if the native hook isn't active.
        self.navigate(event.angleDelta().y());event.accept()

    def toggle_favorites_view(self):
        self.favorites=not self.favorites;self._needs_choice=False;self.refresh()
    def toggle_favorite(self):
        item=self.selected()
        if not item:return
        try:
            self.vault.pin(item.id,not item.pinned)
            self.refresh(preserve=True)
            if self.manager.isVisible(): self.manager.refresh()
            self.set_led("#c084fc",1)
        except Exception:
            self.status.setText("No se pudo fijar")
            self.set_led("#fb923c",1)

    def context_menu(self,pos):
        # Right click selects an item only; no paste is triggered.
        item=self.list.itemAt(pos)
        if item:self.choose_item(item)
        menu=QMenu(self)
        if self.selected():
            menu.addAction("Pegar selección",self.commit)
            menu.addAction("Fijar / quitar favorito",self.toggle_favorite)
        menu.addAction("Mostrar todo" if self.favorites else "Mostrar favoritos",self.toggle_favorites_view)
        menu.addSeparator()
        menu.addAction("Abrir gestor y configuración",self.open_manager)
        menu.addAction("Ocultar",self.hide_quick)
        self.menu_open=True
        self.visibility_changed.emit(False)
        try:menu.exec(self.list.mapToGlobal(pos))
        finally:
            self.menu_open=False
            if self.isVisible():self.visibility_changed.emit(True)

    def open_manager(self):
        self.hide_quick();self.manager.show_panel()

    def commit(self):
        if self.pending_paste:return
        item=self.selected()
        if not item:return
        # Keep an immutable selection and destination across the hide operation.
        text,target=item.text,self.target
        try:
            latest = self.vault.get(item.id)
            if latest is None or latest.kind != "clipboard" or latest.text != text:
                self.refresh(preserve=True)
                self.notice.emit("La selección ya no está disponible. Gira la rueda para elegir de nuevo.")
                return
        except Exception:
            self.refresh(preserve=True)
            self.notice.emit("No se pudo verificar la selección. Ejecuta Doctor.")
            return
        before_hide=foreground()
        # A switch to a different external window is a cancellation of auto-paste,
        # not permission to steal its focus or inject text there.
        eligible=bool(target and valid_target(target) and
                      (before_hide is None or before_hide==target or before_hide.pid==os.getpid()))
        terminal_multiline=bool(eligible and ("\n" in text or "\r" in text)
                                and is_terminal_target(target))
        self.pending_paste=True
        try:
            self.manager.copy_to_clipboard(text)
            sequence=clipboard_sequence()
            self.hide_quick()
        except Exception:
            self.pending_paste=False
            self.notice.emit("No se pudo actualizar el portapapeles.")
            return
        if not eligible or terminal_multiline:
            self.pending_paste=False
            self.notice.emit("Bloque multilínea copiado; revisa antes de pegar en la terminal."
                             if terminal_multiline else "Texto copiado. Pega con Ctrl+V.")
            return

        # Hide first: Windows must have a chance to return focus to the original
        # application. A bounded retry handles delayed foreground activation.
        deadline=time.monotonic()+0.6
        def finish():
            retry=False
            try:
                if self.manager.cb.text()!=text or (sequence is not None and clipboard_sequence()!=sequence):
                    self.notice.emit("El portapapeles cambió; se canceló el pegado automático.")
                elif foreground()==target:
                    # SendInput is attempted just once, avoiding duplicate pastes
                    # even if Windows reports a partial injection.
                    if not paste_if_focused(target):
                        self.notice.emit("Texto copiado; Windows no permitió el pegado automático.")
                elif time.monotonic()<deadline and restore_target(target):
                    QTimer.singleShot(35,finish)
                    retry=True
                else:
                    self.notice.emit("Texto copiado; no se pudo confirmar el destino del pegado.")
            except Exception:
                self.notice.emit("Texto copiado; no se pudo completar el pegado automático.")
            finally:
                if not retry:self.pending_paste=False
        QTimer.singleShot(35,finish)

    def hide_quick(self):
        self.refresh_timer.stop()
        self.hide();self.target=None;self.visibility_changed.emit(False)
    def closeEvent(self,event):
        event.ignore();self.hide_quick()
    def hideEvent(self,event):
        self.refresh_timer.stop()
        self.visibility_changed.emit(False);super().hideEvent(event)
