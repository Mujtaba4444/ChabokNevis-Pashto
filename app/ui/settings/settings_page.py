from PySide6.QtCore import QLocale, Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFontComboBox, QFormLayout, QLabel, QMessageBox, QPushButton,
                               QScrollArea, QSizePolicy, QSlider, QSpinBox, QVBoxLayout, QWidget)

from ...i18n import tr, translator
from ..widgets.common import Card, tlabel


class SettingsPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.setObjectName("page")
        self.ctx = ctx
        s = ctx.settings
        self.controls = {}        # setting name -> its widget (lets tests operate the page like a user)
        self._sync = []           # callables that show the stored value in their control (used after a reset)
        self._spins = []

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        outer.addWidget(scroll)
        body = QWidget()
        body.setObjectName("page")
        scroll.setWidget(body)
        root = QVBoxLayout(body)
        root.setContentsMargins(28, 24, 28, 24)
        root.addWidget(tlabel("settings.title", "pageTitle"))

        def section(title_key):
            card = Card()
            card.box.addWidget(tlabel(title_key, "sectionTitle"))
            form = QFormLayout()
            card.box.addLayout(form)
            root.addWidget(card)
            return form

        def row(form, label_key, widget, tip_key=None):
            if tip_key:
                translator.bind(widget, tip_key, "setToolTip")
            form.addRow(tlabel(label_key), widget)

        def register(show):
            self._sync.append(show)
            show()

        def combo(key, items, key_fmt, defaults=None):
            c = QComboBox()
            translator.bind_combo(c, key_fmt, items, defaults)
            c.currentIndexChanged.connect(lambda _i: s.set(key, c.currentData()))

            def show():
                c.blockSignals(True)
                c.setCurrentIndex(max(0, c.findData(s.get(key))))
                c.blockSignals(False)
            register(show)
            self.controls[key] = c
            return c

        def check(key, text_key=None, tip_key=None):
            c = QCheckBox()
            if text_key is None:
                text_key = key
            if tip_key:
                translator.bind(c, tip_key, "setToolTip")
            c.setChecked(bool(s.get(key)))
            c.toggled.connect(lambda v: s.set(key, v))
            return c

        def spin(key, lo, hi):
            c = QSpinBox()
            c.setRange(lo, hi)
            c.setValue(int(s.get(key)))
            c.valueChanged.connect(lambda v, c=c: s.set(key, c.value()))
            self._spins.append(c)
            self.controls[key] = c
            return c

        def slider(key, lo, hi, step=1):
            c = QSlider(Qt.Horizontal)
            c.setRange(lo, hi)
            c.setSingleStep(step)
            c.setValue(int(s.get(key)))
            c.valueChanged.connect(lambda v: s.set(key, v))
            return c

        # ---- language -----------------------------------------------------------------------
        form = section("settings.section.language")
        lang = QComboBox()                              # language names are always shown in their own script
        for code, native in translator.available():
            lang.addItem(native, code)
        lang.setCurrentIndex(max(0, lang.findData(s.get("ui_language"))))
        lang.currentIndexChanged.connect(lambda _i: s.set("ui_language", lang.currentData()))
        self.controls["ui_language"] = lang
        form.addRow(tlabel("settings.language"), lang)

        # ---- appearance ---------------------------------------------------------------------
        form = section("settings.section.appearance")
        row(form, "settings.theme", combo("theme", ["light", "dark"], "theme.{}"))
        font = QFontComboBox()
        font.setWritingSystem(QFontDatabase.Arabic)
        font.setCurrentText(s.get("font_family"))
        font.currentFontChanged.connect(lambda f: s.set("font_family", f.family()))
        font.setEditable(False)

        self.controls["font_family"] = font
        form.addRow(tlabel("settings.font"), font)
        row(form, "settings.font_size", spin("font_size", 12, 48))

        # ---- typing -------------------------------------------------------------------------
        form = section("settings.section.typing")
        mode = combo("input_mode", ["physical", "os"], "input_mode.{}")
        row(form, "settings.input_mode", mode, "settings.input_mode_tip")
        row(form, "settings.strict", check("strict_mode"), "settings.strict_tip")
        row(form, "settings.stop_on_error", check("stop_on_error"), "settings.stop_on_error_tip")
        row(form, "settings.show_hint", check("show_hint"))

        # ---- keyboard -----------------------------------------------------------------------
        form = section("settings.section.keyboard")
        row(form, "settings.show_keyboard", check("show_keyboard"))
        row(form, "settings.show_hands", check("show_hands"))
        row(form, "settings.show_altgr", check("show_altgr"))
        row(form, "settings.layout", combo("keyboard_layout", list(ctx.layouts), "layout.{}", {k: l.name for k, l in ctx.layouts.items()}))

        # ---- sound --------------------------------------------------------------------------
        form = section("settings.section.sound")
        row(form, "settings.sound", check("sound", "settings.sound", "settings.sound_tip"))

        # Sound selection dropdown
        sound_combo = QComboBox()
        sound_combo.setMinimumWidth(180)
        sound_combo.setMaximumWidth(220)
        self._sound_combo = sound_combo
        self._populate_sound_combo(s)
        translator.watch(lambda _c=None, s=s: self._populate_sound_combo(s))
        sound_combo.currentIndexChanged.connect(lambda _i: s.set("sound_index", self._sound_combo.currentData()))
        form.addRow(tlabel("settings.sound_select_tip"), sound_combo)

        # Preview button
        preview_btn = QPushButton()
        translator.bind(preview_btn, "settings.sound_preview")
        preview_btn.setMinimumWidth(90)
        preview_btn.setMaximumWidth(110)
        preview_btn.setSizePolicy(QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        preview_btn.clicked.connect(lambda: self._preview_sound())
        form.addRow(QLabel(), preview_btn)

        # Volume slider
        volume_slider = slider("sound_volume", 0, 100)
        volume_slider.setFixedHeight(16)
        form.addRow(tlabel("settings.sound_volume"), volume_slider)

        # ---- daily goal ---------------------------------------------------------------------
        form = section("settings.section.goal")
        row(form, "settings.goal", spin("daily_goal_minutes", 1, 240))

        # ---- maintenance --------------------------------------------------------------------
        form = section("settings.section.maintenance")
        reset = QPushButton()
        translator.bind(reset, "settings.reset")
        translator.bind(reset, "settings.reset_tip", "setToolTip")
        reset.clicked.connect(self._confirm_reset)
        form.addRow(reset)

        root.addStretch()
        translator.watch(self._localize_spins)

    def _confirm_reset(self):
        box = QMessageBox(QMessageBox.Question, tr("settings.reset_title"), tr("settings.reset_text"), QMessageBox.Yes | QMessageBox.No, self)
        box.button(QMessageBox.Yes).setText(tr("common.yes"))
        box.button(QMessageBox.No).setText(tr("common.no"))
        box.setDefaultButton(QMessageBox.No)               # the safe answer is the default
        if box.exec() == QMessageBox.Yes:
            self.ctx.settings.reset()
            for show in self._sync:
                show()

    def _populate_sound_combo(self, s):
        from ...i18n import tr
        combo = self._sound_combo
        current = combo.currentData()
        combo.clear()
        for i in range(6):
            combo.addItem(tr(f"settings.sound_option.{i}"), i)
        idx = int(s.get("sound_index"))
        combo.setCurrentIndex(idx)

    def _preview_sound(self):
        """Preview the selected wrong-character sound using the shared sound service."""
        svc = self.ctx.sound_service
        svc.preview_sound(
            int(self.ctx.settings.get("sound_index")),
            self.ctx.settings.get("sound_volume") / 100.0,
        )

    def _localize_spins(self):
        for sp in self._spins:      # spin boxes show digits in the style of the current language
            sp.setLocale(QLocale(translator.meta().get("qt_locale", "en_US")))
