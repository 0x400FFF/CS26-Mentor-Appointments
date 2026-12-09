"""Plain helper functions shared by the GUI test modules."""

from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import QPushButton
from tests.conftest import MONDAY, local_at


def button(widget, text):
    matches = [b for b in widget.findChildren(QPushButton) if b.text() == text]
    assert matches, f"no button labelled {text!r}"
    return matches[0]


def rows(table):
    return [
        [table.item(r, c).text() if table.item(r, c) else "" for c in range(table.columnCount())]
        for r in range(table.rowCount())
    ]


def select_row(table, text, column=0):
    for r in range(table.rowCount()):
        item = table.item(r, column)
        if item is not None and item.text() == text:
            table.selectRow(r)
            return
    raise AssertionError(f"no row with {text!r} in column {column}: {rows(table)}")


def local_date(weekday=MONDAY):
    d = local_at(weekday, 10).date()
    return QDate(d.year, d.month, d.day)
