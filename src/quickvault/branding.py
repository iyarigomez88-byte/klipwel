"""Brand assets and a real initialization-stage splash screen."""
from pathlib import Path
from PySide6.QtCore import Qt, QRect, QSize
from PySide6.QtGui import QIcon, QPixmap, QColor, QFont
from PySide6.QtWidgets import QApplication, QSplashScreen

ASSETS = Path(__file__).resolve().parent / "assets"

def icon():
    return QIcon(str(ASSETS / "icon.png"))

class Splash(QSplashScreen):
    def __init__(self):
        pix = QPixmap(str(ASSETS / "splash.jpg"))
        screen = QApplication.primaryScreen()
        width = min(860, int(screen.availableGeometry().width() * 0.85))
        pix = pix.scaledToWidth(max(320, width), Qt.TransformationMode.SmoothTransformation)
        super().__init__(pix, Qt.WindowType.WindowStaysOnTopHint)
        self.progress = 0
        self.message = "Iniciando…"

    def stage(self, progress, message):
        self.progress, self.message = progress, message
        self.repaint()
        QApplication.processEvents()

    def drawContents(self, painter):
        w, h = self.width(), self.height()
        x, bar_w = int(w * 0.24), int(w * 0.52)
        y = int(h * 0.77)
        font = QFont("Segoe UI", max(10, w//65), QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.setPen(QColor("#68ffc5"))
        painter.drawText(QRect(x, y-28, bar_w, 26), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), self.message)
        painter.drawText(QRect(x, y-28, bar_w, 26), int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter), f"{self.progress:03d}%")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#163d32"))
        painter.drawRoundedRect(QRect(x, y+3, bar_w, 6), 3, 3)
        painter.setBrush(QColor("#43ee9a"))
        painter.drawRoundedRect(QRect(x, y+3, int(bar_w*self.progress/100), 6), 3, 3)
