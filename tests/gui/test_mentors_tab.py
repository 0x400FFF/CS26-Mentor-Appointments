"""MentorsTab: filters, mentor management, retiring, and availability windows."""

import gui
from app.db import mentor_actions, student_actions
from PyQt6.QtCore import QTime
from PyQt6.QtWidgets import QMessageBox
from tests.conftest import MENTOR
from tests.gui.support import button, rows, select_row


def test_mentors_tab_lists_mentors_with_status_and_subjects(school, make):
    tab = make(gui.MentorsTab())
    assert rows(tab.table)[0][0:3] == [MENTOR, "Kelsey Luis Popon", "active"]
    assert "Math" in rows(tab.table)[0][4]


def test_status_filter_limits_list(school, make):
    mentor_actions.retire(MENTOR, "quit")
    tab = make(gui.MentorsTab())
    tab.status_filter.setCurrentText("quit")
    button(tab, "Filter").click()
    assert [r[0] for r in rows(tab.table)] == [MENTOR]


def test_subject_filter_limits_list(school, make):
    tab = make(gui.MentorsTab())
    tab.subject_filter.setText("chemistry")
    button(tab, "Filter").click()
    assert rows(tab.table) == []


def test_status_all_shows_everyone(school, make):
    mentor_actions.retire(MENTOR, "quit")
    tab = make(gui.MentorsTab())
    tab.status_filter.setCurrentText("quit")
    tab.status_filter.setCurrentText("All")
    button(tab, "Filter").click()
    assert len(rows(tab.table)) == 2


def test_make_mentor_from_form(school, dialogs, make):
    student_actions.add_student("202460", "Nia New", "nia@x.edu")
    changed = []
    tab = make(gui.MentorsTab(on_change=lambda: changed.append(True)))
    tab.new_id.setText("202460")
    tab.subjects_edit.setText("math,  physics , math")
    button(tab, "Make mentor").click()

    assert dialogs.last()[1] == "Done"
    assert "Nia New is now a mentor. Subjects: Math, Physics" in dialogs.last()[2]
    assert tab.new_id.text() == "" and tab.subjects_edit.text() == ""
    assert changed == [True]


def test_make_mentor_for_unknown_student_shows_warning(school, dialogs, make):
    tab = make(gui.MentorsTab())
    tab.new_id.setText("999999")
    tab.subjects_edit.setText("Math")
    button(tab, "Make mentor").click()
    assert dialogs.last()[0] == "warning"
    assert "No student with ID 999999" in dialogs.last()[2]


def test_selecting_a_mentor_loads_their_windows(school, make):
    tab = make(gui.MentorsTab())
    select_row(tab.table, MENTOR)
    assert rows(tab.avail_table) == [[rows(tab.avail_table)[0][0], "Mon", "09:00", "12:00"]]


def test_clearing_mentor_filter_clears_availability(school, make):
    tab = make(gui.MentorsTab())
    select_row(tab.table, MENTOR)
    assert tab.avail_table.rowCount() == 1
    tab.subject_filter.setText("chemistry")
    button(tab, "Filter").click()
    assert tab.avail_table.rowCount() == 0


def test_replace_subjects_of_selected_mentor(school, dialogs, make):
    tab = make(gui.MentorsTab())
    select_row(tab.table, MENTOR)
    tab.subjects_edit.setText("Cybersecurity, Physics")
    button(tab, "Replace subjects of selected").click()

    kind, title, text = dialogs.last()
    assert (kind, title) == ("information", "Done")
    listed = text.removeprefix("Kelsey Luis Popon now teaches: ").split(", ")
    assert set(listed) == {"Cybersecurity", "Physics"}  # order is insertion order
    subjects = next(r[4] for r in rows(tab.table) if r[0] == MENTOR)
    assert set(subjects.split(", ")) == {"Cybersecurity", "Physics"}


def test_replace_subjects_without_selection_prompts_user(school, dialogs, make):
    tab = make(gui.MentorsTab())
    tab.subjects_edit.setText("Physics")
    button(tab, "Replace subjects of selected").click()
    assert dialogs.last() == ("information", "Select a mentor", "Select a mentor in the table first.")
    assert mentor_actions.list_mentors()[0].specialization[0].specialization == "Math"


def test_retire_asks_for_confirmation_and_marks_quit(school, dialogs, make):
    changed = []
    tab = make(gui.MentorsTab(on_change=lambda: changed.append(True)))
    select_row(tab.table, MENTOR)
    button(tab, "Mark selected as quit").click()

    assert dialogs.kinds() == ["question", "information"]
    assert dialogs.calls[0][2] == f"Mark mentor {MENTOR} as quit?"
    assert dialogs.last()[2] == "Kelsey Luis Popon marked as quit."
    assert changed == [True]


def test_retire_declined_changes_nothing(school, dialogs, make):
    dialogs.answer = QMessageBox.StandardButton.No
    changed = []
    tab = make(gui.MentorsTab(on_change=lambda: changed.append(True)))
    select_row(tab.table, MENTOR)
    button(tab, "Mark selected as quit").click()

    assert dialogs.kinds() == ["question"]
    assert mentor_actions.list_mentors(status="active")[0].student.student_id == MENTOR
    assert changed == []


def test_mark_graduated_button(school, dialogs, make):
    tab = make(gui.MentorsTab())
    select_row(tab.table, MENTOR)
    button(tab, "Mark selected as graduated").click()
    assert dialogs.last()[2] == "Kelsey Luis Popon marked as graduated."


def test_retire_without_selection_prompts_user(school, dialogs, make):
    tab = make(gui.MentorsTab())
    button(tab, "Mark selected as quit").click()
    assert dialogs.kinds() == ["information"]
    assert dialogs.last()[1] == "Select a mentor"


def test_retire_already_retired_shows_warning(school, dialogs, make):
    mentor_actions.retire(MENTOR, "quit")
    tab = make(gui.MentorsTab())
    select_row(tab.table, MENTOR)
    button(tab, "Mark selected as quit").click()
    assert dialogs.last()[0] == "warning"
    assert "already quit" in dialogs.last()[2]


def test_add_window_to_selected_mentor(school, dialogs, make):
    tab = make(gui.MentorsTab())
    select_row(tab.table, MENTOR)
    tab.day_combo.setCurrentIndex(1)  # Tue
    tab.start_edit.setTime(QTime(13, 0))
    tab.end_edit.setTime(QTime(14, 30))
    button(tab, "Add window").click()

    assert ["Tue", "13:00", "14:30"] == rows(tab.avail_table)[-1][1:]
    assert len(mentor_actions.list_availability(MENTOR)) == 2


def test_add_overlapping_window_shows_warning(school, dialogs, make):
    tab = make(gui.MentorsTab())
    select_row(tab.table, MENTOR)
    button(tab, "Add window").click()  # default Mon 09:00-12:00 clashes with fixture
    assert dialogs.last()[0] == "warning"
    assert "overlaps" in dialogs.last()[2]


def test_add_window_without_selection_prompts_user(school, dialogs, make):
    tab = make(gui.MentorsTab())
    button(tab, "Add window").click()
    assert dialogs.last()[1] == "Select a mentor"


def test_remove_selected_window(school, dialogs, make):
    tab = make(gui.MentorsTab())
    select_row(tab.table, MENTOR)
    window_id = rows(tab.avail_table)[0][0]
    select_row(tab.avail_table, window_id)
    button(tab, "Remove selected window").click()

    assert tab.avail_table.rowCount() == 0
    assert mentor_actions.list_availability(MENTOR) == []


def test_remove_window_without_window_selected_prompts(school, dialogs, make):
    tab = make(gui.MentorsTab())
    select_row(tab.table, MENTOR)
    button(tab, "Remove selected window").click()
    assert dialogs.last() == ("information", "Select a window", "Select a window to remove.")


def test_remove_window_without_mentor_selected_prompts(school, dialogs, make):
    tab = make(gui.MentorsTab())
    button(tab, "Remove selected window").click()
    assert dialogs.last()[1] == "Select a mentor"
