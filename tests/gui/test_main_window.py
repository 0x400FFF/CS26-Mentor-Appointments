"""Window: tab layout and cross-tab refresh behaviour."""

import gui
from app.db import mentor_actions, student_actions
from tests.conftest import MENTOR
from tests.gui.support import button, rows


def test_window_has_three_tabs(school, make):
    w = make(gui.Window())
    titles = [w.tabs.tabText(i) for i in range(w.tabs.count())]
    assert titles == ["Students", "Mentors", "Appointments"]
    assert w.windowTitle() == "Mentoring Platform"


def test_switching_to_students_tab_reloads_it(school, make):
    w = make(gui.Window())
    w.tabs.setCurrentIndex(2)  # move away first: re-selecting the current tab emits no signal
    student_actions.add_student("202470", "Added Elsewhere", "e@x.edu")
    w.tabs.setCurrentIndex(0)
    assert any(r[0] == "202470" for r in rows(w.students_tab.table))


def test_switching_to_mentors_tab_reloads_it(school, make):
    w = make(gui.Window())
    mentor_actions.retire(MENTOR, "quit")
    w.tabs.setCurrentIndex(1)
    assert rows(w.mentors_tab.table)[0][2] == "quit"


def test_making_a_mentor_refreshes_the_students_tab(school, make):
    student_actions.add_student("202480", "Becomes Mentor", "b@x.edu")
    w = make(gui.Window())
    assert [r for r in rows(w.students_tab.table) if r[0] == "202480"][0][3] == "student"

    w.mentors_tab.new_id.setText("202480")
    w.mentors_tab.subjects_edit.setText("Math")
    button(w.mentors_tab, "Make mentor").click()

    assert [r for r in rows(w.students_tab.table) if r[0] == "202480"][0][3] == "mentor"
