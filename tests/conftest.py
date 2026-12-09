r"""Shared fixtures. Every test gets an empty, throwaway SQLite database."""

import os
import tempfile
from datetime import datetime, time, timedelta

# Must be set before app.db.engine is imported (it reads MENTORING_DB at import time).
os.environ["MENTORING_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")

import pytest
from app.db import mentor_actions, student_actions
from app.db.appointments import APP_TZ
from app.db.engine import engine
from app.db.models import Base

# Student IDs (6 digits). Keep MENTOR before MENTOR2 and both before MENTEE3 (tests rely on order).
MENTEE = "202401"  # Minx Mimisue
MENTEE2 = "202402"  # Kasane Teto
MENTOR = "202400"  # Kelsey Luis Popon
MENTOR2 = "202403"  # Janlex Pal Agonia
MENTEE3 = "202404"  # Ara Modereito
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
    """Two mentors (both teach Math, available Monday 09:00-12:00) and three mentees.

    Insertion order matters: MENTEE, MENTEE2, MENTOR, MENTOR2, MENTEE3.
    """
    student_actions.add_student(MENTEE, "Minx Mimisue", "mentee1@example.com")
    student_actions.add_student(MENTEE2, "Kasane Teto", "mentee2@example.com")
    student_actions.add_student(MENTOR, "Kelsey Luis Popon", "mentor1@example.com")
    student_actions.add_student(MENTOR2, "Janlex Pal Agonia", "mentor2@example.com")
    student_actions.add_student(MENTEE3, "Ara Modereito", "mentee3@example.com")
    for sid in (MENTOR, MENTOR2):
        mentor_actions.add_mentor(sid, ["math"])
        mentor_actions.add_availability(sid, MONDAY, time(9), time(12))
    return True
