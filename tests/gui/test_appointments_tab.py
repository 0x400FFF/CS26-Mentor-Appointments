"""AppointmentsTab: booking form, upcoming list, and cancelling."""

import gui
from app.db import appointments
from PyQt6.QtCore import QTime
from PyQt6.QtWidgets import QMessageBox
from tests.conftest import MENTEE, MENTEE2, MENTOR, MONDAY, local_at
from tests.gui.support import button, local_date, rows, select_row


def test_book_appointment_from_form(school, dialogs, make):
    tab = make(gui.AppointmentsTab())
    tab.mentee_edit.setText(MENTEE)
    tab.mentor_edit.setText(MENTOR)
    tab.subject_edit.setText("math")
    tab.date_edit.setDate(local_date(MONDAY))
    tab.time_edit.setTime(QTime(10, 0))
    button(tab, "Book appointment").click()

    kind, title, text = dialogs.last()
    assert (kind, title) == ("information", "Done")
    assert text.startswith("Booked appointment 1: Math on ")
    # lookup box is filled in with the mentee's ID so the new booking is visible
    assert tab.lookup_edit.text() == MENTEE
    assert len(rows(tab.table)) == 1


def test_book_appointment_keeps_existing_lookup_text(school, dialogs, make):
    tab = make(gui.AppointmentsTab())
    tab.lookup_edit.setText(MENTEE2)
    tab.mentee_edit.setText(MENTEE)
    tab.mentor_edit.setText(MENTOR)
    tab.subject_edit.setText("Math")
    tab.date_edit.setDate(local_date(MONDAY))
    button(tab, "Book appointment").click()
    assert tab.lookup_edit.text() == MENTEE2


def test_booking_error_shows_warning_and_saves_nothing(school, dialogs, make):
    tab = make(gui.AppointmentsTab())
    tab.mentee_edit.setText(MENTEE)
    tab.mentor_edit.setText(MENTOR)
    tab.subject_edit.setText("Physics")  # mentor does not teach it
    tab.date_edit.setDate(local_date(MONDAY))
    button(tab, "Book appointment").click()

    assert dialogs.last()[0] == "warning"
    assert "doesn't teach Physics" in dialogs.last()[2]
    assert appointments.list_appointments(MENTEE) == []


def test_booking_outside_availability_is_refused(school, dialogs, make):
    tab = make(gui.AppointmentsTab())
    tab.mentee_edit.setText(MENTEE)
    tab.mentor_edit.setText(MENTOR)
    tab.subject_edit.setText("Math")
    tab.date_edit.setDate(local_date(MONDAY))
    tab.time_edit.setTime(QTime(12, 0))  # window ends at 12:00, end is exclusive
    button(tab, "Book appointment").click()
    assert "not available" in dialogs.last()[2]


def test_show_upcoming_lists_role_and_counterpart(school, make):
    appointments.book_appointment(MENTEE, MENTOR, "Math", local_at(MONDAY, 10))
    tab = make(gui.AppointmentsTab())
    tab.lookup_edit.setText(MENTEE)
    button(tab, "Show upcoming").click()

    row = rows(tab.table)[0]
    assert row[1:4] == ["mentee", "Kelsey Luis Popon", "Math"]
    assert "Mon" in row[4]


def test_mentor_sees_the_same_appointment_as_mentor(school, make):
    appointments.book_appointment(MENTEE, MENTOR, "Math", local_at(MONDAY, 10))
    tab = make(gui.AppointmentsTab())
    tab.lookup_edit.setText(MENTOR)
    button(tab, "Show upcoming").click()
    assert rows(tab.table)[0][1:3] == ["mentor", "Minx Mimisue"]


def test_show_upcoming_with_bad_id_shows_warning(school, dialogs, make):
    tab = make(gui.AppointmentsTab())
    tab.lookup_edit.setText("abc")
    button(tab, "Show upcoming").click()
    assert dialogs.last()[0] == "warning"
    assert "exactly 6 digits" in dialogs.last()[2]


def test_cancel_without_selection_prompts_user(school, dialogs, make):
    tab = make(gui.AppointmentsTab())
    button(tab, "Cancel selected").click()
    assert dialogs.last()[1] == "Select an appointment"


def test_cancel_selected_appointment(school, dialogs, make):
    appt = appointments.book_appointment(MENTEE, MENTOR, "Math", local_at(MONDAY, 10))
    tab = make(gui.AppointmentsTab())
    tab.lookup_edit.setText(MENTEE)
    button(tab, "Show upcoming").click()
    select_row(tab.table, str(appt.id))
    button(tab, "Cancel selected").click()

    assert dialogs.kinds()[-2:] == ["question", "information"]
    assert dialogs.last()[2] == f"Appointment {appt.id} cancelled."
    assert rows(tab.table) == []  # cancelled rows no longer listed


def test_cancel_declined_keeps_appointment(school, dialogs, make):
    dialogs.answer = QMessageBox.StandardButton.No
    appt = appointments.book_appointment(MENTEE, MENTOR, "Math", local_at(MONDAY, 10))
    tab = make(gui.AppointmentsTab())
    tab.lookup_edit.setText(MENTEE)
    button(tab, "Show upcoming").click()
    select_row(tab.table, str(appt.id))
    button(tab, "Cancel selected").click()

    assert dialogs.kinds() == ["question"]
    assert len(appointments.list_appointments(MENTEE)) == 1


def test_third_party_sees_no_appointments_to_cancel(school, dialogs, make):
    """The list is filtered by the typed ID, so a non-participant has nothing to select.
    The logic layer also refuses third-party cancels (tested in test_appointments.py)."""
    appointments.book_appointment(MENTEE, MENTOR, "Math", local_at(MONDAY, 10))
    tab = make(gui.AppointmentsTab())
    tab.lookup_edit.setText(MENTEE2)
    button(tab, "Show upcoming").click()
    assert rows(tab.table) == []
