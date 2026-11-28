"""A fake PySide6 so the application's Python logic can run headless where Qt is not installed.

It implements the *behaviour* the application relies on (signals, combo boxes, check boxes, layouts that count their items,
tables, button groups, message boxes that return an answer, ...). Everything else is accepted silently.
LIMIT: because unknown Qt methods are accepted, it cannot prove that a real Qt call exists or is used correctly;
it only proves that our own Python logic runs without errors."""
import sys
import types


class _Flag:
    def __init__(self, name):
        self.name = name

    def __or__(self, other):
        return _Flag(f"{self.name}|{getattr(other, 'name', other)}")

    __ror__ = __or__
    __and__ = __or__

    def __eq__(self, other):
        return isinstance(other, _Flag) and other.name == self.name

    def __hash__(self):
        return hash(self.name)

    def __repr__(self):
        return f"<{self.name}>"


class _Meta(type):
    def __getattr__(cls, name):                       # enum members: Qt.AlignRight, QSizePolicy.Expanding, ...
        if name.startswith("__"):
            raise AttributeError(name)
        return _Flag(name)


class _Bound:
    def __init__(self):
        self.slots = []

    def connect(self, fn):
        self.slots.append(fn)

    def emit(self, *a):
        for fn in list(self.slots):
            _call_like_pyside(fn, a)


def _call_like_pyside(fn, args):
    """PySide calls a slot with as many arguments as it accepts (a no-argument lambda may be connected to a signal that carries a value)."""
    import inspect
    try:
        params = inspect.signature(fn).parameters.values()
    except (TypeError, ValueError):
        return fn(*args)
    if any(p.kind == p.VAR_POSITIONAL for p in params):
        return fn(*args)
    n = sum(p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD) for p in params)
    return fn(*args[:n])


class Signal:
    def __init__(self, *a):
        pass

    def __set_name__(self, owner, name):
        self.name = name

    def __get__(self, inst, owner):
        return self if inst is None else inst.__dict__.setdefault("_sig_" + self.name, _Bound())


class _Dyn(metaclass=_Meta):
    """Accepts any call / attribute; attributes are cached so signals (`x.clicked.connect`) stay the same object."""
    def __init__(self, *a, **k):
        self._handlers = []

    def __call__(self, *a, **k):
        return _Dyn()

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        d = _Dyn()
        object.__setattr__(self, name, d)
        return d

    def connect(self, fn):
        self._handlers.append(fn)

    def emit(self, *a):
        for h in list(self._handlers):
            h(*a)

    def __iter__(self):
        return iter(())

    def __len__(self):
        return 0

    def __bool__(self):                  # a Qt object is always "true", even though it reports no length
        return True


class QObject(_Dyn):
    pass


class QWidget(QObject):
    def __init__(self, *a, **k):
        super().__init__()
        self._enabled, self._visible, self._blocked = True, True, False

    def setEnabled(self, v):
        self._enabled = bool(v)

    def isEnabled(self):
        return self._enabled

    def setVisible(self, v):
        self._visible = bool(v)

    def hide(self):
        self._visible = False

    def show(self):
        self._visible = True

    def isVisible(self):
        return self._visible

    def blockSignals(self, b):
        old = getattr(self, "_blocked", False)
        self._blocked = bool(b)
        return old


class QLabel(QWidget):
    def __init__(self, text="", *a):
        super().__init__()
        self._text = str(text)

    def setText(self, t):
        self._text = str(t)

    def text(self):
        return self._text


class QPushButton(QWidget):
    clicked = Signal()
    toggled = Signal(bool)

    def __init__(self, text="", *a):
        super().__init__()
        self._text, self._checked, self._group, self._tip = str(text), False, None, ""

    def setText(self, t):
        self._text = str(t)

    def text(self):
        return self._text

    def setToolTip(self, t):
        self._tip = t

    def setCheckable(self, v):
        pass

    def setChecked(self, v):
        self._checked = bool(v)
        if v and self._group:
            for b in self._group._buttons:
                if b is not self:
                    b._checked = False

    def isChecked(self):
        return self._checked

    def click(self):
        self.clicked.emit()


class QButtonGroup(QObject):
    def __init__(self, *a):
        super().__init__()
        self._buttons, self._ids = [], {}

    def addButton(self, b, id=-1):
        self._buttons.append(b)
        self._ids[id] = b
        b._group = self

    def button(self, i):
        return self._ids.get(i)

    def checkedId(self):
        for i, b in self._ids.items():
            if b.isChecked():
                return i
        return -1


class QCheckBox(QWidget):
    toggled = Signal(bool)

    def __init__(self, *a):
        super().__init__()
        self._checked, self._text, self._tip = False, "", ""

    def setChecked(self, v):
        v = bool(v)
        if v != self._checked:
            self._checked = v
            if not getattr(self, "_blocked", False):
                self.toggled.emit(v)

    def isChecked(self):
        return self._checked

    def setText(self, t):
        self._text = t

    def setToolTip(self, t):
        self._tip = t


class QComboBox(QWidget):
    currentIndexChanged = Signal(int)

    def __init__(self, *a):
        super().__init__()
        self._items, self._index = [], -1

    def addItem(self, text, data=None):
        self._items.append([str(text), data])
        if self._index == -1:
            self._index = 0
            if not getattr(self, "_blocked", False):
                self.currentIndexChanged.emit(0)

    def count(self):
        return len(self._items)

    def itemData(self, i):
        return self._items[i][1]

    def itemText(self, i):
        return self._items[i][0]

    def setItemText(self, i, t):
        self._items[i][0] = str(t)

    def findData(self, d):
        for i, it in enumerate(self._items):
            if it[1] == d:
                return i
        return -1

    def currentIndex(self):
        return self._index

    def setCurrentIndex(self, i):
        if i != self._index and 0 <= i < len(self._items):
            self._index = i
            if not getattr(self, "_blocked", False):
                self.currentIndexChanged.emit(i)

    def currentData(self):
        return self._items[self._index][1] if self._index >= 0 else None

    def currentText(self):
        return self._items[self._index][0] if self._index >= 0 else ""

    def setCurrentText(self, t):
        self._cur_text = t


class QFontComboBox(QComboBox):
    currentFontChanged = Signal(object)

    def setCurrentText(self, t):
        self._cur_text = t

    def currentText(self):
        return getattr(self, "_cur_text", "")


class QSpinBox(QWidget):
    valueChanged = Signal(int)

    def __init__(self, *a):
        super().__init__()
        self._v, self._lo, self._hi = 0, 0, 99

    def setRange(self, lo, hi):
        self._lo, self._hi = lo, hi

    def setValue(self, v):
        v = max(self._lo, min(self._hi, int(v)))
        if v != self._v:
            self._v = v
            if not getattr(self, "_blocked", False):
                self.valueChanged.emit(v)

    def value(self):
        return self._v


class QProgressBar(QWidget):
    def __init__(self, *a):
        super().__init__()
        self._v = 0

    def setValue(self, v):
        self._v = v

    def value(self):
        return self._v


class QStackedWidget(QWidget):
    def __init__(self, *a):
        super().__init__()
        self._w, self._i = [], 0

    def addWidget(self, w):
        self._w.append(w)

    def setCurrentIndex(self, i):
        self._i = i

    def currentIndex(self):
        return self._i


class QTableWidgetItem(_Dyn):
    def __init__(self, text=""):
        super().__init__()
        self._text = str(text)

    def text(self):
        return self._text


class QTableWidget(QWidget):
    def __init__(self, rows=0, cols=0, *a):
        super().__init__()
        self._rows, self._cols, self._cells, self._headers = rows, cols, {}, []

    def setRowCount(self, n):
        self._rows = n
        self._cells = {k: v for k, v in self._cells.items() if k[0] < n}

    def rowCount(self):
        return self._rows

    def columnCount(self):
        return self._cols

    def setItem(self, r, c, item):
        assert r < self._rows and c < self._cols, f"cell ({r},{c}) outside {self._rows}x{self._cols}"
        self._cells[(r, c)] = item

    def item(self, r, c):
        return self._cells.get((r, c))

    def setHorizontalHeaderLabels(self, labels):
        assert len(labels) == self._cols, f"{len(labels)} header labels for {self._cols} columns"
        self._headers = list(labels)


class QPlainTextEdit(QWidget):
    def __init__(self, *a):
        super().__init__()
        self._text = ""

    def setPlainText(self, t):
        self._text = t

    def toPlainText(self):
        return self._text


class QMessageBox(QWidget):
    Ok, Yes, No = 1024, 16384, 65536
    answer = Yes                    # what exec() returns; tests change it
    shown = []

    def __init__(self, icon=None, title="", text="", buttons=0, parent=None):
        super().__init__()
        self.title, self.text = title, text
        self._buttons = {}

    def button(self, which):
        return self._buttons.setdefault(which, QPushButton())

    def exec(self):
        QMessageBox.shown.append((self.title, self.text))
        return QMessageBox.answer


class QTimer(QObject):
    timeout = Signal()
    pending = []                    # (ms, callback) queued by singleShot; run_pending() plays them

    def __init__(self, *a):
        super().__init__()
        self._active = False

    def setInterval(self, ms):
        pass

    def start(self, *a):
        self._active = True

    def stop(self):
        self._active = False

    def isActive(self):
        return self._active

    @staticmethod
    def singleShot(ms, fn):
        QTimer.pending.append((ms, fn))

    @staticmethod
    def run_pending():
        while QTimer.pending:
            QTimer.pending.pop(0)[1]()


class _Layout(_Dyn):
    def __init__(self, *a):
        super().__init__()
        self._items = []

    def addWidget(self, w, *a, **k):
        self._items.append(("w", w))

    def addLayout(self, l, *a, **k):
        self._items.append(("l", l))

    def addStretch(self, *a):
        self._items.append(("s", None))

    def addRow(self, *a):
        self._items.append(("r", a))

    def count(self):
        return len(self._items)

    def takeAt(self, i):
        kind, obj = self._items.pop(i)
        item = _Dyn()
        item.widget = lambda: obj if kind == "w" else None
        return item


class QVBoxLayout(_Layout):
    pass


class QHBoxLayout(_Layout):
    pass


class QGridLayout(_Layout):
    pass


class QFormLayout(_Layout):
    pass


class QApplication(QObject):
    _instance = None

    def __init__(self, *a):
        super().__init__()
        self.direction, self.font, self.stylesheet = None, None, ""
        QApplication._instance = self

    @staticmethod
    def instance():
        return QApplication._instance or QApplication([])

    def setLayoutDirection(self, d):
        self.direction = d

    def setFont(self, f):
        self.font = f

    def setStyleSheet(self, s):
        self.stylesheet = s


class QLocale(_Dyn):
    default = None

    def __init__(self, name=""):
        super().__init__()
        self.name = name

    @staticmethod
    def setDefault(loc):
        QLocale.default = loc


class QFont(_Dyn):
    def __init__(self, *a):
        super().__init__()
        self.families, self.size = [], 0

    def setFamilies(self, f):
        self.families = list(f)

    def setPointSize(self, n):
        self.size = n


class QFontDatabase(_Dyn):
    installed = ["Segoe UI", "Tahoma", "Noto Naskh Arabic"]

    @staticmethod
    def families():
        return list(QFontDatabase.installed)

    @staticmethod
    def addApplicationFont(path):
        return 0


class QFontMetrics(_Dyn):
    missing = set()

    def __init__(self, *a):
        super().__init__()

    def inFontUcs4(self, cp):
        return cp not in QFontMetrics.missing


class QTextEdit(QWidget):
    class ExtraSelection:
        def __init__(self):
            self.cursor, self.format = None, None


_NAMED = {c.__name__: c for c in (
    QObject, QWidget, QLabel, QPushButton, QButtonGroup, QCheckBox, QComboBox, QFontComboBox, QSpinBox, QProgressBar, QStackedWidget,
    QTableWidgetItem, QTableWidget, QPlainTextEdit, QMessageBox, QTimer, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout,
    QApplication, QLocale, QFont, QFontDatabase, QFontMetrics, QTextEdit)}
_NAMED["Signal"] = Signal
_generic = {}


def _lookup(name):
    if name in _NAMED:
        return _NAMED[name]
    if name not in _generic:
        _generic[name] = type(name, (QWidget,), {})
    return _generic[name]


class _Qt(metaclass=_Meta):
    pass


def install() -> bool:
    """Install the fake unless the real PySide6 is available. Returns True when the fake is in use."""
    if "PySide6.fake" in sys.modules:
        return True
    try:
        import PySide6  # noqa: F401
        return False
    except ImportError:
        pass
    pkg = types.ModuleType("PySide6")
    pkg.__path__ = []
    for sub in ("QtCore", "QtGui", "QtWidgets"):
        mod = types.ModuleType(f"PySide6.{sub}")
        mod.__getattr__ = _lookup
        setattr(pkg, sub, mod)
        sys.modules[f"PySide6.{sub}"] = mod
    sys.modules["PySide6.QtCore"].Qt = _Qt
    sys.modules["PySide6"] = pkg
    sys.modules["PySide6.fake"] = types.ModuleType("PySide6.fake")
    return True
