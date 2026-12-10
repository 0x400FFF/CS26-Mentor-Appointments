"""Read-only mentor queries for the GUI.
This allows students to see which mentors are available today.
"""

from datetime import UTC, datetime

from app.db.appointments import APP_TZ
from app.db.engine import SessionLocal
from app.db.models import MentorAvailability, MentorProfile, MentorSpecialization
from sqlalchemy import select
from sqlalchemy.orm import selectinload


def list_available_now(subject: str | None = None) -> list[MentorProfile]:
    """Active mentors whose weekly window covers the current local time."""
    local = datetime.now(UTC).astimezone(APP_TZ)
    with SessionLocal() as session:
        stmt = (
            select(MentorProfile)
            .where(
                MentorProfile.status == "active",
                MentorProfile.availability.any(
                    (MentorAvailability.weekday == local.weekday())
                    & (MentorAvailability.start_time <= local.time())
                    & (MentorAvailability.end_time > local.time())
                ),
            )
            .options(
                selectinload(MentorProfile.specialization),
                selectinload(MentorProfile.student),
            )
            .order_by(MentorProfile.id)
        )
        if subject is not None:
            wanted = subject.strip().title()
            # Match one specialization without duplicating mentor rows.
            stmt = stmt.where(
                MentorProfile.specialization.any(
                    MentorSpecialization.specialization == wanted
                )
            )
        return list(session.scalars(stmt))


def list_available_today() -> list[tuple[MentorProfile, list[MentorAvailability]]]:
    """Active mentors with at least one window today, plus today's windows."""
    today = datetime.now(UTC).astimezone(APP_TZ).weekday()
    with SessionLocal() as session:
        stmt = (
            select(MentorProfile)
            .where(
                MentorProfile.status == "active",
                MentorProfile.availability.any(MentorAvailability.weekday == today),
            )
            .options(
                selectinload(MentorProfile.specialization),
                selectinload(MentorProfile.student),
                selectinload(MentorProfile.availability),
            )
            .order_by(MentorProfile.id)
        )
        return [
            (
                m,
                # Keep only today's windows and order them by start time.
                sorted(
                    (w for w in m.availability if w.weekday == today),
                    key=lambda w: w.start_time,
                ),
            )
            for m in session.scalars(stmt)
        ]
