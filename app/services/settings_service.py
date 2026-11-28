from PySide6.QtCore import QObject, Signal

from ..core.constants import DEFAULT_SETTINGS
from ..core.settings_schema import SPECS, sanitize


class SettingsService(QObject):
    changed = Signal(str)

    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        stored = repo.load()
        # unknown (old) keys are ignored; every stored value is checked against its spec
        self._v = {k: sanitize(k, stored[k]) if k in stored else d for k, d in DEFAULT_SETTINGS.items()}

    def get(self, key):
        return self._v.get(key, DEFAULT_SETTINGS.get(key))

    def set(self, key, value):
        if key not in SPECS:
            raise KeyError(f"unknown setting: {key}")
        value = sanitize(key, value)
        if self._v.get(key) == value:
            return
        self._v[key] = value
        self.repo.save(key, value)
        self.changed.emit(key)

    def reset(self):
        """Back to the defaults (progress and statistics are not touched)."""
        for key, default in DEFAULT_SETTINGS.items():
            self.set(key, default)
