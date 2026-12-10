from datetime import UTC, datetime, time, timedelta

import pytest

from app.db import appointments, mentor_actions
from app.db.appointments import AppointmentError
from app.db.engine import SessionLocal
from app.db.helpers import ServiceError, find_mentor
from app.db.models import Appointment, MentorAvailability
from tests.conftest import MENTEE, MENTEE2, MENTOR, MENTOR2, MONDAY, TUESDAY, local_at


def book(mentee=MENTEE, mentor=MENTOR, subject="Math", when=None):
    return appointments.book_appointment(
        mentee, mentor, subject, when or local_at(MONDAY, 10)
    )


# ---- booking: happy path ----------------------------------------------------


def test_booking_inside_a_window_succeeds(school):
    appt = book()
    assert appt.status == "scheduled"
    assert appt.subject == "Math"


def test_booking_normalizes_subject_case(school):
    assert book(subject="  MATH ").subject == "Math"


def test_booking_stores_naive_utc(school):
    # 10:00 Manila (UTC+8) is 02:00 UTC; SQLite holds naive UTC.
    appt = book()
    assert appt.scheduled_at == local_at(MONDAY, 10).astimezone(UTC).replace(
        tzinfo=None
    )
    assert appt.scheduled_at.hour == 2


def test_booking_accepts_utc_input_for_the_same_instant(school):
    when = local_at(MONDAY, 10).astimezone(UTC)
    assert book(when=when).scheduled_at.hour == 2


# ---- booking: availability boundaries (window is 09:00-12:00, end exclusive)


def test_start_of_window_is_allowed(school):
    assert book(when=local_at(MONDAY, 9)).status == "scheduled"


def test_end_of_window_is_rejected(school):
    with pytest.raises(AppointmentError, match="not available"):
        book(when=local_at(MONDAY, 12))


def test_just_before_window_is_rejected(school):
    with pytest.raises(AppointmentError, match="not available"):
        book(when=local_at(MONDAY, 8, 59))


def test_wrong_weekday_is_rejected(school):
    with pytest.raises(AppointmentError, match="not available"):
        book(when=local_at(TUESDAY, 10))


# ---- booking: rules --------------------------------------------------------


def test_naive_datetime_is_rejected(school):
    with pytest.raises(AppointmentError, match="time zone"):
        book(when=local_at(MONDAY, 10).replace(tzinfo=None))


def test_past_time_is_rejected(school):
    past = datetime.now(UTC) - timedelta(hours=1)
    with pytest.raises(AppointmentError, match="in the future"):
        book(when=past)


def test_self_mentoring_is_rejected(school):
    with pytest.raises(AppointmentError, match="with yourself"):
        book(mentee=MENTOR, mentor=MENTOR)


def test_inactive_mentor_cannot_be_booked(school):
    mentor_actions.retire(MENTOR)
    with pytest.raises(AppointmentError, match="no longer an active mentor"):
        book()


def test_subject_the_mentor_does_not_teach_is_rejected(school):
    with pytest.raises(AppointmentError, match="doesn't teach Physics"):
        book(subject="Physics")


def test_mentor_cannot_be_double_booked_by_another_mentee(school):
    book(mentee=MENTEE)
    with pytest.raises(AppointmentError, match="already has a session"):
        book(mentee=MENTEE2)


def test_mentee_cannot_be_double_booked_with_another_mentor(school):
    book(mentor=MENTOR)
    with pytest.raises(AppointmentError, match="already has a session"):
        book(mentor=MENTOR2)


def test_cancelled_slot_can_be_rebooked(school):
    first = book()
    appointments.cancel_appointment(first.id, MENTEE)
    assert book(mentee=MENTEE2).status == "scheduled"


def test_unknown_mentee_is_rejected(school):
    with pytest.raises(ServiceError, match="No student with ID"):
        book(mentee="999999")


# ---- cancelling ------------------------------------------------------------


def test_student_can_cancel_their_own_appointment(school):
    appt = book()
    assert appointments.cancel_appointment(appt.id, MENTEE).status == "cancelled"


def test_mentor_can_cancel_the_appointment(school):
    appt = book()
    assert appointments.cancel_appointment(appt.id, MENTOR).status == "cancelled"


def test_third_party_cannot_cancel(school):
    appt = book()
    with pytest.raises(AppointmentError, match="Only the mentor or the student"):
        appointments.cancel_appointment(appt.id, MENTEE2)


def test_cancelling_twice_is_rejected(school):
    appt = book()
    appointments.cancel_appointment(appt.id, MENTEE)
    with pytest.raises(AppointmentError, match="Only scheduled"):
        appointments.cancel_appointment(appt.id, MENTEE)


def test_cancelling_unknown_appointment_is_rejected(school):
    with pytest.raises(AppointmentError, match="not found"):
        appointments.cancel_appointment(9999, MENTEE)


def test_cannot_cancel_once_started(school):
    appt = book()
    with SessionLocal() as s, s.begin():
        row = s.get(Appointment, appt.id)
        row.scheduled_at = datetime.now(UTC).replace(tzinfo=None) - timedelta(minutes=5)
    with pytest.raises(AppointmentError, match="already started"):
        appointments.cancel_appointment(appt.id, MENTEE)


# ---- listing ---------------------------------------------------------------


def test_list_shows_future_scheduled_with_role_labels(school):
    appt = book()
    as_mentee = appointments.list_appointments(MENTEE)
    as_mentor = appointments.list_appointments(MENTOR)
    assert [(a.id, role) for a, role in as_mentee] == [(appt.id, "mentee")]
    assert [(a.id, role) for a, role in as_mentor] == [(appt.id, "mentor")]


def test_list_hides_cancelled_appointments(school):
    appt = book()
    appointments.cancel_appointment(appt.id, MENTEE)
    assert appointments.list_appointments(MENTEE) == []


def test_list_hides_past_appointments(school):
    appt = book()
    with SessionLocal() as s, s.begin():
        s.get(Appointment, appt.id).scheduled_at = datetime(2020, 1, 1)
    assert appointments.list_appointments(MENTEE) == []


def test_list_is_ordered_and_limited(school):
    book(when=local_at(MONDAY, 11))
    book(mentee=MENTEE2, when=local_at(MONDAY, 9))
    book(mentee=MENTEE, mentor=MENTOR2, when=local_at(MONDAY, 10))
    times = [a.scheduled_at for a, _ in appointments.list_appointments(MENTEE, limit=2)]
    assert times == sorted(times)
    assert len(times) == 2


# ---- known gaps (strict xfail: they will start failing, and be promoted, once built)


@pytest.mark.xfail(strict=True, reason="attendance marking is not implemented yet")
def test_attendance_can_be_marked():
    assert hasattr(appointments, "mark_attendance")


@pytest.mark.xfail(
    strict=True, reason="retiring a mentor does not cancel their appointments yet"
)
def test_quitting_mentor_cancels_scheduled_appointments(school):
    appt = book()
    mentor_actions.retire(MENTOR)
    with SessionLocal() as s:
        assert s.get(Appointment, appt.id).status == "cancelled"


# ---- closed hours: 9 PM to 8 AM local time -----------------------------------


@pytest.fixture
def late_shift(school):
    """Tuesday 07:00-22:00, inserted directly.

    ``add_availability`` now rejects windows that reach into closed hours, so the
    fixture bypasses it to prove booking still guards against legacy/raw data.
    """
    with SessionLocal() as session, session.begin():
        profile = find_mentor(session, MENTOR)
        profile.availability.append(
            MentorAvailability(
                weekday=TUESDAY, start_time=time(7), end_time=time(22)
            )
        )
    return True


@pytest.mark.parametrize("hour, minute", [(21, 0), (23, 30), (0, 0), (7, 59)])
def test_booking_during_closed_hours_is_rejected(late_shift, hour, minute):
    with pytest.raises(AppointmentError, match="is closed"):
        book(when=local_at(TUESDAY, hour, minute))


@pytest.mark.parametrize("hour, minute", [(8, 0), (20, 59)])
def test_booking_just_outside_closed_hours_is_allowed(late_shift, hour, minute):
    assert book(when=local_at(TUESDAY, hour, minute)).status == "scheduled"


def test_closed_hours_are_checked_before_availability(school):
    # No Tuesday window at all: the closed message should still win.
    with pytest.raises(AppointmentError, match="is closed"):
        book(when=local_at(TUESDAY, 22))
