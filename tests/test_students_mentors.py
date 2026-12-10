from datetime import date, time

import pytest

from app.db import mentor_actions, student_actions
from app.db.helpers import ServiceError, clean_student_id, normalize_subjects
from tests.conftest import MENTEE, MENTOR, MONDAY, TUESDAY


# ---- helpers -------------------------------------------------------------

def test_clean_student_id_strips_whitespace():
    assert clean_student_id(" 202401 ") == "202401"


@pytest.mark.parametrize(
    "bad", ["12345", "1234567", "20240a", "", "２０２４０１", "٢٠٢٤٠١"]
)
def test_clean_student_id_rejects_wrong_length_or_non_ascii_digits(bad):
    with pytest.raises(ServiceError, match="exactly 6 digits"):
        clean_student_id(bad)


def test_normalize_subjects_trims_titlecases_dedupes_and_sorts():
    assert normalize_subjects([" math", "Math ", "cybersecurity", "  "]) == (
        "Cybersecurity",
        "Math",
    )


# ---- students --------------------------------------------------------------

def test_add_student_saves_trimmed_fields():
    s = student_actions.add_student(" 202401 ", " Minx Mimisue ", " mentee1@example.com ")
    assert (s.student_id, s.name, s.umindanao_email) == ("202401", "Minx Mimisue", "mentee1@example.com")


def test_add_student_rejects_duplicate_id():
    student_actions.add_student(MENTEE, "Ana", "a@x.edu")
    with pytest.raises(ServiceError, match="already in use"):
        student_actions.add_student(MENTEE, "Someone Else", "b@x.edu")


@pytest.mark.parametrize("name, email", [("", "a@x.edu"), ("   ", "a@x.edu"), ("Ana", " ")])
def test_add_student_rejects_blank_name_or_email(name, email):
    with pytest.raises(ServiceError, match="cannot be blank"):
        student_actions.add_student(MENTEE, name, email)


def test_add_student_rejects_bad_id_before_touching_db():
    with pytest.raises(ServiceError, match="exactly 6 digits"):
        student_actions.add_student("abc", "Ana", "a@x.edu")


def test_list_students_is_ordered_and_respects_limit():
    student_actions.add_student("202410", "C", "c@x.edu")
    student_actions.add_student("202408", "B", "b@x.edu")
    student_actions.add_student("202405", "A", "a@x.edu")
    all_ids = [s.student_id for s in student_actions.list_students()]
    assert all_ids == ["202410", "202408", "202405"]  # insertion (id) order
    assert len(student_actions.list_students(limit=2)) == 2


def test_update_student_changes_only_given_fields():
    student_actions.add_student(MENTEE, "Ana", "a@x.edu")
    s = student_actions.update_student(MENTEE, name="Minx Mimisue")
    assert (s.name, s.umindanao_email) == ("Minx Mimisue", "a@x.edu")


def test_update_unknown_student_raises():
    with pytest.raises(ServiceError, match="No student with ID"):
        student_actions.update_student(MENTEE, name="X")


# ---- mentors ---------------------------------------------------------------

def test_add_mentor_normalizes_subjects(school):
    m = mentor_actions.list_mentors()[0]
    assert [sp.specialization for sp in m.specialization] == ["Math"]


def test_add_mentor_twice_is_rejected(school):
    with pytest.raises(ServiceError, match="already a mentor"):
        mentor_actions.add_mentor(MENTOR, ["Math"])


def test_add_mentor_for_unknown_student_is_rejected():
    with pytest.raises(ServiceError, match="No student with ID"):
        mentor_actions.add_mentor("999999", ["Math"])


def test_set_mentor_subjects_replaces_the_list(school):
    m = mentor_actions.set_mentor_subjects(MENTOR, ["Cybersecurity", "physics"])
    assert sorted(sp.specialization for sp in m.specialization) == ["Cybersecurity", "Physics"]


def test_list_mentors_filters_by_subject_case_insensitively(school):
    found = mentor_actions.list_mentors(subject="MATH")
    assert {m.student.student_id for m in found} == {MENTOR, "202403"}
    assert mentor_actions.list_mentors(subject="Chemistry") == []


def test_list_mentors_filters_by_status(school):
    mentor_actions.retire(MENTOR, "quit")
    assert [m.student.student_id for m in mentor_actions.list_mentors(status="quit")] == [MENTOR]
    assert len(mentor_actions.list_mentors(status="active")) == 1


# ---- availability ----------------------------------------------------------

def test_availability_rejects_end_not_after_start(school):
    with pytest.raises(ServiceError, match="End time must be after start time"):
        mentor_actions.add_availability(MENTOR, TUESDAY, time(10), time(10))


def test_availability_rejects_overlap_on_same_day(school):
    with pytest.raises(ServiceError, match="overlaps"):
        mentor_actions.add_availability(MENTOR, MONDAY, time(11), time(13))


def test_availability_allows_touching_windows(school):
    w = mentor_actions.add_availability(MENTOR, MONDAY, time(12), time(14))
    assert (w.start_time, w.end_time) == (time(12), time(14))


def test_availability_allows_overlap_on_a_different_day(school):
    w = mentor_actions.add_availability(MENTOR, TUESDAY, time(9), time(12))
    assert w.weekday == TUESDAY


@pytest.mark.parametrize(
    "start, end",
    [
        (time(21), time(22)),   # entirely after closing
        (time(23), time(23, 30)),
        (time(6), time(9)),     # starts before opening
        (time(7, 30), time(8)),  # entirely before opening
        (time(19), time(21, 30)),  # ends after closing
        (time(7), time(22)),    # covers the whole day
    ],
)
def test_availability_rejects_windows_in_closing_hours(school, start, end):
    with pytest.raises(ServiceError, match="operating hours"):
        mentor_actions.add_availability(MENTOR, TUESDAY, start, end)
    assert {w.weekday for w in mentor_actions.list_availability(MENTOR)} == {MONDAY}


@pytest.mark.parametrize(
    "start, end", [(time(8), time(9)), (time(20), time(21)), (time(8), time(21))]
)
def test_availability_allows_windows_within_operating_hours(school, start, end):
    w = mentor_actions.add_availability(MENTOR, TUESDAY, start, end)
    assert (w.start_time, w.end_time) == (start, end)


def test_list_availability_is_sorted_by_day_then_start(school):
    mentor_actions.add_availability(MENTOR, TUESDAY, time(14), time(15))
    mentor_actions.add_availability(MENTOR, MONDAY, time(13), time(14))
    rows = [(w.weekday, w.start_time) for w in mentor_actions.list_availability(MENTOR)]
    assert rows == [(MONDAY, time(9)), (MONDAY, time(13)), (TUESDAY, time(14))]


def test_remove_availability_removes_only_that_window(school):
    windows = mentor_actions.list_availability(MENTOR)
    mentor_actions.remove_availability(MENTOR, windows[0].id)
    assert mentor_actions.list_availability(MENTOR) == []


def test_remove_unknown_window_is_rejected(school):
    with pytest.raises(ServiceError, match="No availability window"):
        mentor_actions.remove_availability(MENTOR, 9999)


# ---- retiring a mentor -----------------------------------------------------

def test_retire_defaults_to_quit_and_records_end_date(school):
    m = mentor_actions.retire(MENTOR)
    assert m.status == "quit"
    assert m.end_date == date.today()


def test_retire_as_graduated(school):
    assert mentor_actions.retire(MENTOR, "graduated").status == "graduated"


def test_retire_rejects_unknown_status(school):
    with pytest.raises(ServiceError, match="quit or graduated"):
        mentor_actions.retire(MENTOR, "active")


def test_retire_twice_is_rejected(school):
    mentor_actions.retire(MENTOR)
    with pytest.raises(ServiceError, match="already quit"):
        mentor_actions.retire(MENTOR, "graduated")


def test_retire_keeps_the_person_record(school):
    mentor_actions.retire(MENTOR)
    assert student_actions.list_students()[2].student_id == MENTOR
