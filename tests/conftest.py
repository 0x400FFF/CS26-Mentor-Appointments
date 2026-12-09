"""Shared fixtures. Every test gets an empty, throwaway SQLite database."""

import os
import tempfile
from datetime import datetime, time, timedelta

# Must be set before app.db.engine is imported (it reads MENTORING_DB at import time).
os.environ["MENTORING_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")

import pytest  # noqa: E402

from app.db import student_actions, mentor_actions  # noqa: E402
from app.db.appointments import APP_TZ  # noqa: E402
from app.db.engine import engine  # noqa: E402
from app.db.models import Base  # noqa: E402

MENTEE = "202401"
MENTEE2 = "202402"
MENTOR = "202400"
MENTOR2 = "202403"
MONDAY, TUESDAY = 0, 1


def local_at(weekday: int, hour: int, minute: int = 0) -> datetime:
    """A timezone-aware Asia/Manila datetime on the given weekday, at least a week away."""
    now = datetime.now(APP_TZ)
    days_ahead = (weekday - now.weekday()) % 7 + 7
    day = now.date() + timedelta(days=days_ahead)
    return datetime.combine(day, time(hour, minute), tzinfo=APP_TZ)


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture
def school():
    """Four students; two mentors who teach Math, each available Monday 09:00-12:00."""
    student_actions.add_student(MENTEE, "Ana Cruz", "ana@umindanao.edu")
    student_actions.add_student(MENTEE2, "Ben Lim", "ben@umindanao.edu")
    student_actions.add_student(MENTOR, "Mia Mentor", "mia@umindanao.edu")
    student_actions.add_student(MENTOR2, "Leo Mentor", "leo@umindanao.edu")
    for sid in (MENTOR, MENTOR2):
        mentor_actions.add_mentor(sid, ["math"])
        mentor_actions.add_availability(sid, MONDAY, time(9), time(12))
    return True
