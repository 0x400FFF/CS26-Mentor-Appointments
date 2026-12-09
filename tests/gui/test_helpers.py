"""Tests for the shared GUI helpers (table, selection, error routing)."""

import gui
from tests.gui.support import rows


def test_split_subjects_drops_blank_entries():
    assert gui.split_subjects("Math, , Physics,") == ["Math", " Physics"]
    assert gui.split_subjects("") == []


def test_subjects_of_shows_dash_when_none(school):
    from app.db.models import MentorProfile

    m = MentorProfile()
    assert gui.subjects_of(m) == "-"


def test_make_table_is_read_only_and_selects_rows(make):
    from PyQt6.QtWidgets import QAbstractItemView

    t = make(gui.make_table(["A", "B"]))
    assert t.editTriggers() == QAbstractItemView.EditTrigger.NoEditTriggers
    assert t.selectionBehavior() == QAbstractItemView.SelectionBehavior.SelectRows
    assert t.columnCount() == 2


def test_show_rows_renders_none_as_blank(make):
    t = make(gui.make_table(["A", "B"]))
    gui.show_rows(t, [("x", None), (1, "y")])
    assert rows(t) == [["x", ""], ["1", "y"]]


def test_selected_text_returns_none_without_selection(make):
    t = make(gui.make_table(["A"]))
    gui.show_rows(t, [("x",)])
    assert gui.selected_text(t) is None
    t.selectRow(0)
    assert gui.selected_text(t) == "x"


def test_run_returns_result_on_success(dialogs, make):
    w = make(gui.QWidget())
    assert gui.run(w, lambda: 42) == (True, 42)
    assert dialogs.calls == []


def test_run_shows_warning_for_domain_error(dialogs, make):
    from app.db.helpers import ServiceError

    w = make(gui.QWidget())

    def boom():
        raise ServiceError("nope")

    assert gui.run(w, boom) == (False, None)
    assert dialogs.last() == ("warning", "ServiceError", "nope")


def test_run_shows_critical_for_sql_error(dialogs, make):
    from sqlalchemy.exc import OperationalError

    w = make(gui.QWidget())

    def boom():
        raise OperationalError("SELECT 1", {}, Exception("disk I/O error"))

    assert gui.run(w, boom) == (False, None)
    kind, title, text = dialogs.last()
    assert kind == "critical" and title == "OperationalError"
    assert "disk I/O error" in text
