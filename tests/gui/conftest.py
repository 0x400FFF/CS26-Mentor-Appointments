"""Fixtures for GUI tests. Runs headless via the offscreen Qt platform.

Dialogs are replaced with a recorder so tests never block on a modal window.
"""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PyQt6.QtWidgets import QMessageBox  # noqa: E402


@pytest.fixture(autouse=True)
def _qt(qapp):
    """pytest-qt's qapp creates the QApplication once for the session."""
    return qapp


class Dialogs:
    def __init__(self):
        self.calls = []  # (kind, title, text)
        self.answer = QMessageBox.StandardButton.Yes

    def last(self):
        return self.calls[-1]

    def kinds(self):
        return [c[0] for c in self.calls]


@pytest.fixture(autouse=True)
def dialogs(monkeypatch):
    """Autouse: a real modal QMessageBox would block the run forever."""
    d = Dialogs()

    def recorder(kind):
        def fake(parent, title, text="", *args, **kwargs):
            d.calls.append((kind, title, text))
            return d.answer if kind == "question" else None

        return fake

    for kind in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, kind, staticmethod(recorder(kind)))
    return d


@pytest.fixture
def make(qtbot):
    """Build a widget and register it with qtbot so it is cleaned up after the test."""

    def _make(widget):
        qtbot.addWidget(widget)
        return widget

    return _make


# ---------------------------------------------------------------- helpers
