"""The database itself should reject bad rows, even if the logic layer is bypassed."""

import pytest
from sqlalchemy.exc import IntegrityError

from app.db.engine import SessionLocal
from app.db.models import (
    Appointment,
    MentorAvailability,
    MentorProfile,
    Student,
)
from datetime import datetime, time


def _insert(obj):
    with SessionLocal() as s, s.begin():
        s.add(obj)


def test_student_id_format_is_enforced_by_check_constraint():
    with pytest.raises(IntegrityError):
        _insert(Student(student_id="12ab34", name="X", umindanao_email="x@x"))


def test_duplicate_student_id_is_rejected():
    _insert(Student(student_id="202401", name="A", umindanao_email="a@x"))
    with pytest.raises(IntegrityError):
        _insert(Student(student_id="202401", name="B", umindanao_email="b@x"))


def test_one_mentor_profile_per_person():
    _insert(Student(student_id="202400", name="M", umindanao_email="m@x"))
    with SessionLocal() as s:
        sid = s.query(Student.id).filter_by(student_id="202400").scalar()
    _insert(MentorProfile(student_pk=sid, status="active"))
    with pytest.raises(IntegrityError):
        _insert(MentorProfile(student_pk=sid, status="active"))


def test_weekday_out_of_range_is_rejected():
    with pytest.raises(IntegrityError):
        _insert(MentorAvailability(mentor_profile_id=1, weekday=7,
                                   start_time=time(9), end_time=time(10)))


def test_window_end_must_follow_start():
    with pytest.raises(IntegrityError):
        _insert(MentorAvailability(mentor_profile_id=1, weekday=0,
                                   start_time=time(10), end_time=time(10)))


def test_appointment_status_is_restricted():
    with pytest.raises(IntegrityError):
        _insert(Appointment(mentor_id=1, student_id=1, subject="Math",
                            scheduled_at=datetime(2030, 1, 1), status="maybe"))


def test_foreign_keys_are_enforced():
    # Relies on the PRAGMA foreign_keys listener in app/db/engine.py.
    with pytest.raises(IntegrityError):
        _insert(Appointment(mentor_id=999, student_id=999, subject="Math",
                            scheduled_at=datetime(2030, 1, 1)))
