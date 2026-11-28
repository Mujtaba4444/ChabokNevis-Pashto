"""PashtoType entry point."""
import sys

from PySide6.QtGui import QFontDatabase, QIcon
from PySide6.QtWidgets import QApplication

from app.core.config import resource_path
from app.core.constants import APP_ID, APP_NAME


def _set_windows_app_id():
    """Give the process its own Windows taskbar identity (separate from other Qt apps)."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except Exception:
            pass


def main() -> int:
    _set_windows_app_id()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setStyle("Fusion")
    icon = resource_path("icons", "pashtotype.ico")
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    # Load any bundled fonts (drop .ttf/.otf files into app/resources/fonts)
    for ttf in resource_path("fonts").glob("*.[to]tf"):
        QFontDatabase.addApplicationFont(str(ttf))

    from app.ui.main_window import MainWindow

    window = MainWindow()
    window.showMaximized()      # open filling the whole screen (F11 toggles true full screen)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
