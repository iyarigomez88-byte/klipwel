"""Six selectable, high-contrast local themes, persisted as a name only."""
THEMES = {
    "obsidian": ("Obsidian", "#10171b", "#172229", "#263741", "#41535c", "#e5eff1", "#8ba1ab", "#55e3b3", "#24463e"),
    "cyberpunk": ("Cyberpunk", "#181023", "#251932", "#342247", "#594168", "#f4e9ff", "#b6a2ce", "#d084ff", "#49305e"),
    "ocean": ("Ocean", "#0e1e2c", "#142b3d", "#22455b", "#3c6076", "#e0f4ff", "#9abbce", "#38bdf8", "#21516c"),
    "crimson": ("Crimson", "#221216", "#321d24", "#482a33", "#764754", "#fce8ec", "#c6a1a9", "#fb7185", "#643442"),
    "midnight": ("Midnight", "#101322", "#1b2034", "#292e49", "#434a6e", "#eef0ff", "#a7afd3", "#a5b4fc", "#353e71"),
    "arctic": ("Ártico", "#edf2f6", "#ffffff", "#dce8ee", "#b6c6cf", "#16252f", "#536a78", "#087f83", "#c6e8e5"),
}

def stylesheet(key):
    _, bg, panel, button, border, fg, muted, accent, selected = THEMES[key]
    return f"""
QWidget {{ background: {bg}; color: {fg}; font-family: "Segoe UI"; font-size: 12px; }}
QLabel#brand {{ color: {accent}; font-size: 20px; font-weight: 700; }}
QLabel#subbrand {{ color: {muted}; font-size: 10px; font-weight: 600; }}
QLabel#muted, QLabel#footer {{ color: {muted}; font-size: 11px; }}
QLabel#footer {{ font-size: 10px; }}
QLineEdit,QPlainTextEdit,QListWidget,QComboBox,QDateEdit,QSpinBox {{ background: {panel}; border: 1px solid {border}; border-radius: 7px; padding: 6px; selection-background-color: {selected}; selection-color: {fg}; }}
QComboBox QAbstractItemView {{ background: {panel}; color: {fg}; selection-background-color: {selected}; }}
QPushButton {{ background: {button}; border: 1px solid {border}; border-radius: 7px; padding: 6px 9px; }}
QPushButton:hover {{ border-color: {accent}; background: {selected}; }}
QPushButton#primary {{ background: {accent}; color: {bg}; border-color: {accent}; font-weight: 700; }}
QListWidget::item {{ border-bottom: 1px solid {border}; padding: 3px 1px; }}
QListWidget::item:selected {{ background: {selected}; color: {fg}; }}
QListWidget::item:hover {{ background: {button}; }}
QCheckBox {{ spacing: 7px; }}
QScrollBar:vertical {{ background: {panel}; width: 9px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {border}; min-height: 28px; border-radius: 4px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
"""
