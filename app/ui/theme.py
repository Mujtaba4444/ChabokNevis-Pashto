from string import Template

LIGHT = dict(
    name="light",
    primary="#0D2746",      # Primary brand Navy Blue
    secondary="#163858",    # Secondary navy
    bg="#F4F6F9",           # Light background
    card="#FFFFFF",         # Card background
    text="#172536",         # Primary text
    muted="#718096",        # Secondary text
    border="#DFE5EC",       # Borders
    success="#2E9D63",      # Correct typing
    error="#DC4545",        # Incorrect typing
    sidebar="#0D2746",      # Sidebar
    sidebar_text="#F4F6F9", # Sidebar text
    success_bg="#E3F4EA",   # Light green tint behind correct characters
    error_bg="#FAE3E3",     # Light red tint behind incorrect characters
    cur_bg="#FDF2D4",       # Soft gold highlight on the current character
    key="#FFFFFF",          # Keycaps
    stat_value="#0D2746",   # StatCard values (navy in light)
)

DARK = dict(
    name="dark",
    primary="#0D2746",      # Primary brand Navy Blue (dark)
    secondary="#163858",    # Secondary navy (dark)
    bg="#0A1120",           # Deep navy background
    card="#1A1F2D",         # Dark card background
    text="#E0E6F2",         # Light text for readability
    muted="#A8B8C8",        # Muted text
    border="#1E2633",       # Dark border
    success="#4CAF7D",      # Readable green for correct typing
    error="#E06A6A",        # Readable red for incorrect typing
    sidebar="#081625",      # Very dark sidebar
    sidebar_text="#C1C9D3", # Light sidebar text
    success_bg="#14301F",   # Dark green tint behind correct characters
    error_bg="#3A1B1B",     # Dark red tint behind incorrect characters
    cur_bg="#2C2412",       # Dark gold highlight on the current character
    key="#1A1F2D",          # Dark keycaps
    stat_value="#F2B705",   # StatCard values (gold in dark)
)

_current = LIGHT


def set_theme(name: str):
    global _current
    _current = DARK if name == "dark" else LIGHT


def colors() -> dict:
    return _current


_QSS = Template("""
QWidget { color: $text; }
QMainWindow, QWidget#page, QScrollArea, QScrollArea > QWidget > QWidget { background: $bg; }
QWidget#sidebar { background: $sidebar; }
QLabel#brand { color: white; font-size: 20px; font-weight: 700; padding: 18px 16px; background: transparent; }
QPushButton#nav { color: $sidebar_text; background: transparent; border: none; text-align: $nav_align;
  padding: 11px 18px; border-radius: 8px; margin: 2px 10px; }
QPushButton#nav:hover { background: rgba(255,255,255,0.09); }
QPushButton#nav:checked { background: #F2B705; color: #0D2746; font-weight: 600; }
QLabel#pageTitle { font-size: 26px; font-weight: 700; background: transparent; }
QLabel#sectionTitle { font-size: 16px; font-weight: 600; background: transparent; }
QLabel#muted { color: $muted; background: transparent; }
QLabel#cardValue { font-size: 26px; font-weight: 700; color: $stat_value; background: transparent; }
QLabel { background: transparent; }
QFrame#card { background: $card; border: 1px solid $border; border-radius: 12px; }
QPushButton { background: $card; border: 1px solid $border; border-radius: 8px; padding: 8px 16px; }
QPushButton:hover { border-color: #F2B705; }
QPushButton:checked { background: #F2B705; color: #0D2746; border-color: #F2B705; }
QPushButton:disabled { color: $muted; }
QPushButton#primary { background: #F2B705; color: #0D2746; border: none; font-weight: 600; }
QPushButton#primary:hover { background: #ffe68d; color: #0D2746; }
QPlainTextEdit#typingArea { background: $card; border: 1px solid $border; border-radius: 12px; padding: 14px; color: $text; }
QPlainTextEdit, QLineEdit, QComboBox, QSpinBox, QFontComboBox { background: $card; border: 1px solid $border; border-radius: 6px; padding: 4px 8px; }
QComboBox QAbstractItemView { background: $card; color: $text; selection-background-color: #F2B705; selection-color: #0D2746; }
QProgressBar { background: $border; border: none; border-radius: 5px; height: 10px; text-align: center; color: transparent; }
QProgressBar::chunk { background: #F2B705; border-radius: 5px; }
QTableWidget { background: $card; border: 1px solid $border; gridline-color: $border; }
QHeaderView::section { background: $bg; border: none; padding: 6px; font-weight: 600; }
QCheckBox {
    background: transparent;
    spacing: 10px;
    min-width: 20px;
    min-height: 20px;
}
QCheckBox::indicator {
    width: 20px;
    height: 20px;
    border: 2px solid $border;
    border-radius: 4px;
    background: $card;
}
QCheckBox::indicator:hover {
    border-color: $secondary;
    background: $bg;
}
QCheckBox::indicator:checked {
    background: #F2B705;
    border-color: #F2B705;
}
QCheckBox::indicator:checked:hover {
    background: #ffe68d;
    border-color: #ffe68d;
}
""")


def stylesheet(rtl: bool = False) -> str:
    return _QSS.substitute(_current, nav_align="right" if rtl else "left")