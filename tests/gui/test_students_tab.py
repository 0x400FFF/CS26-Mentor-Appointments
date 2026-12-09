"""StudentsTab: listing, adding students, validation and refresh."""

import gui
from app.db import student_actions
from tests.conftest import MENTEE, MENTOR
from tests.gui.support import button, rows


def test_students_tab_lists_existing_students_with_roles(school, make):
    tab = make(gui.StudentsTab())
    by_id = {r[0]: r for r in rows(tab.table)}
    assert by_id[MENTEE][3] == "student"
    assert by_id[MENTOR][3] == "mentor"


def test_add_student_saves_and_clears_form(school, dialogs, make):
    tab = make(gui.StudentsTab())
    tab.id_edit.setText("202499")
    tab.name_edit.setText("New Person")
    tab.email_edit.setText("new@umindanao.edu")
    button(tab, "Add student").click()

    assert dialogs.last() == ("information", "Done", "Added New Person (student ID 202499).")
    assert [s.student_id for s in student_actions.list_students()].count("202499") == 1
    assert (tab.id_edit.text(), tab.name_edit.text(), tab.email_edit.text()) == ("", "", "")
    assert any(r[0] == "202499" for r in rows(tab.table))


def test_add_student_with_bad_id_shows_warning_and_keeps_form(school, dialogs, make):
    tab = make(gui.StudentsTab())
    tab.id_edit.setText("12")
    tab.name_edit.setText("Short Id")
    tab.email_edit.setText("s@x.edu")
    button(tab, "Add student").click()

    assert dialogs.last()[0] == "warning"
    assert "exactly 6 digits" in dialogs.last()[2]
    assert tab.name_edit.text() == "Short Id"  # not cleared on failure


def test_add_duplicate_student_shows_warning(school, dialogs, make):
    tab = make(gui.StudentsTab())
    tab.id_edit.setText(MENTEE)
    tab.name_edit.setText("Dup")
    tab.email_edit.setText("d@x.edu")
    button(tab, "Add student").click()
    assert dialogs.last()[0] == "warning"
    assert "already in use" in dialogs.last()[2]


def test_students_refresh_button_reloads_table(school, make):
    tab = make(gui.StudentsTab())
    student_actions.add_student("202450", "Late Add", "late@x.edu")
    button(tab, "Refresh").click()
    assert any(r[0] == "202450" for r in rows(tab.table))
