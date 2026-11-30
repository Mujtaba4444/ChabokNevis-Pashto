from PySide6.QtCore import QLocale, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QScreen
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QButtonGroup, QHBoxLayout, QMainWindow, QMessageBox, QPushButton, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget)

from ..core.constants import DEFAULT_LANGUAGE, NAV_ITEMS
from ..i18n import Raw, tr, translator
from ..services.context import build_context
from . import theme
from .fonts import ui_family_chain
from .about_page import AboutPage
from .dashboard.dashboard_page import DashboardPage
from .games.games_page import GamesPage
from .learn.learn_page import LearnPage
from .practice.practice_page import PracticePage
from .settings.settings_page import SettingsPage
from .speed_test.speed_test_page import SpeedTestPage
from .statistics.statistics_page import StatisticsPage
from .widgets.common import tlabel


class MainWindow(QMainWindow):
    def __init__(self, ctx=None):
        super().__init__()
        self.ctx = ctx or build_context()
        # Use available screen geometry to avoid taskbar overlap
        screen = QGuiApplication.primaryScreen().availableGeometry()
        # Use 90% of available height, 90% of available width, centered
        available_w = screen.width()
        available_h = screen.height()
        # Apply 90% scaling factor and center the window
        new_w = int(available_w * 0.9)
        new_h = int(available_h * 0.9)
        self.resize(new_w, new_h)
        # Center the window
        self.move((available_w - new_w) // 2, (available_h - new_h) // 2)
        # Set minimum size to ensure UI fits when snapped to half screen
        self.setMinimumSize(800, 500)
        saved = self.ctx.settings.get("ui_language")
        translator.set_language(translator.resolve(saved, DEFAULT_LANGUAGE))   # saved choice, Pashto by default
        self._apply_style()
        # connected before any page, so direction/fonts are updated before the pages re-translate
        translator.languageChanged.connect(lambda _c: self._apply_style())
        self.ctx.settings.changed.connect(self._on_setting)
        translator.bind(self, "app.title", "setWindowTitle")

        central = QWidget()
        self.setCentralWidget(central)
        row = QHBoxLayout(central)                  # in RTL Qt mirrors this row: the sidebar moves to the right
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        side = QWidget(); side.setObjectName("sidebar"); side.setFixedWidth(260)
        side.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(0, 0, 0, 12)
        sl.addWidget(tlabel("app.brand", "brand"))
        self.group = QButtonGroup(self)
        self.stack = QStackedWidget()
        self.pages = {}
        factories = {"dashboard": DashboardPage, "learn": LearnPage, "practice": PracticePage, "speed_test": SpeedTestPage,
                     "games": GamesPage, "statistics": StatisticsPage, "settings": SettingsPage, "about": AboutPage}
        for i, (key, _title) in enumerate(NAV_ITEMS):
            page = factories[key](self.ctx)
            self.pages[key] = page
            self.stack.addWidget(page)
            b = QPushButton(); b.setObjectName("nav"); b.setCheckable(True)
            translator.bind(b, f"nav.{key}")
            b.clicked.connect(lambda _=False, k=key: self.navigate(k))
            self.group.addButton(b, i); sl.addWidget(b)
        sl.addStretch()
        self.pages["dashboard"].navigate.connect(self.navigate)
        row.addWidget(side, 0)  # sidebar doesn't stretch
        row.addWidget(self.stack, 1)  # stack stretches
        self.navigate("dashboard")
        QShortcut(QKeySequence(Qt.Key_F11), self, activated=self._toggle_fullscreen)
        if self.ctx.recovered_from:                  # a damaged progress file was replaced: tell the user once, after the window is up
            QTimer.singleShot(0, self._announce_recovery)

    # ---- navigation ------------------------------------------------------------
    def navigate(self, key: str):
        keys = [k for k, _ in NAV_ITEMS]
        i = keys.index(key)
        self.group.button(i).setChecked(True)
        self.stack.setCurrentIndex(i)
        page = self.pages[key]
        if hasattr(page, "refresh"):
            page.refresh()

    def _announce_recovery(self):
        box = QMessageBox(QMessageBox.Warning, tr("db.recovered_title"), tr("db.recovered_text", path=Raw(self.ctx.recovered_from)), QMessageBox.Ok, self)
        box.button(QMessageBox.Ok).setText(tr("common.ok"))
        box.exec()

    def _toggle_fullscreen(self):
        self.showMaximized() if self.isFullScreen() else self.showFullScreen()

    # ---- settings / language / style ---------------------------------------------
    def _on_setting(self, key: str):
        if key == "theme":
            self._apply_style()
        elif key == "ui_language":
            saved = self.ctx.settings.get("ui_language")
            translator.set_language(translator.resolve(saved, DEFAULT_LANGUAGE))
        elif key == "sound":
            self.ctx.sound_service.set_enabled(bool(self.ctx.settings.get("sound")))
        elif key == "sound_index":
            self.ctx.sound_service.set_sound(int(self.ctx.settings.get("sound_index")))
        elif key == "sound_volume":
            self.ctx.sound_service.set_volume(self.ctx.settings.get("sound_volume") / 100.0)

    def _apply_style(self):
        """Theme + language dependent look: layout direction, locale, fonts, stylesheet."""
        theme.set_theme(self.ctx.settings.get("theme"))
        meta = translator.meta()
        app = QApplication.instance()
        app.setLayoutDirection(translator.direction())          # Qt.RightToLeft mirrors every layout
        QLocale.setDefault(QLocale(meta.get("qt_locale", "en_US")))
        f = QFont()
        f.setFamilies(ui_family_chain(meta))
        f.setPointSize(int(meta.get("font_size", 10)))
        app.setFont(f)
        app.setStyleSheet(theme.stylesheet(translator.is_rtl))

    def closeEvent(self, e):
        for p in self.pages.values():
            if hasattr(p, "panel"):
                p.panel.stop()
        self.ctx.sound_service.shutdown()
        self.ctx.db.close()
        super().closeEvent(e)
