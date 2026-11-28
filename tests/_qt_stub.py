"""Kept for the older tests: installs the fake Qt (tests/fake_qt.py) when PySide6 is not installed."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import fake_qt  # noqa: E402


def install():
    return fake_qt.install()
