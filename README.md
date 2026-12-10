# Mentoring Platform: Appointment Booking and Mentor Management
## Technical Documentation – CS 26 Final Project

## 1. Project Information

| Field | Details |
|---|---|
| Project title | Mentoring Platform: Appointment Booking and Mentor Management |
| Student | Kelsey Luis Popon & Janlex Pal Agonia |
| Course | CS 26 – Software Development Fundamentals |
| Document | Final Project – Technical Documentation |
| Development tools | Python 3.14, PyQt6, SQLAlchemy, SQLite, pytest |
| Submission date | December 10, 2026 |

## 2. System Overview, Objectives, and Requirements

### 2.1 Problem Description

The **Mentoring Platform** is a Python desktop application for managing a peer-mentoring service. It stores students, designates some of them as mentors with subjects and weekly availability, and lets a student book a one-on-one appointment with a mentor through a PyQt6 interface backed by SQLite.

Without a shared system, mentees do not know which mentors teach a subject or when they are free, and mentors can be booked twice at the same time. Coordinators have no reliable record of who has quit or graduated. The application replaces these ad-hoc arrangements with a single record of who can teach what, when they are free, and which sessions are booked.

### 2.2 Intended Users

- **Mentees:** Students who want help in a subject and need to book a session with a mentor.
- **Mentors:** Students who teach a subject and provide weekly availability.
- **Coordinators:** Staff who register people, manage mentor status, and review records.

### 2.3 Objectives

The main goal is to digitize the paperwork workflow, not replace it. Paper forms are still needed because they require the Dean's signature. The program keeps an organized digital record that supports the paper process.

1. Digitally record students with a unique 6-digit ID and non-blank name and email, so records are easy to find and are not duplicated.
2. Digitally record mentors, their subjects (`math` and `Math` both become `Math`), and their status (active, quit, or graduated) with an end date.
3. Provide a desktop interface for listing students and mentors, with mentor filtering by status or subject.
4. Let students book an appointment only when the mentor is available at the requested day and time, so appointments can be requested without back-and-forth messaging.
5. Save all records in a SQLite file so they persist between runs and are created automatically if the file is missing.

### 2.4 Functional Requirements

| ID | Requirement | Implementation / status |
|---|---|---|
| FR-01 | Register students | Students tab calls `student_actions.add_student()` after validating the 6-digit ID and non-blank fields |
| FR-02 | View students | Students tab loads `student_actions.list_students()` into a table |
| FR-03 | Register mentors | Mentors tab calls `mentor_actions.add_mentor()` for an existing student |
| FR-04 | Manage mentor subjects | Mentors tab calls `set_mentor_subjects()` to replace the selected mentor's subjects |
| FR-05 | Retire mentors | Mentors tab records `quit` or `graduated` status and an end date |
| FR-06 | Manage weekly availability | Mentors tab adds, lists, and removes availability windows and rejects overlaps and closed-hour windows |
| FR-07 | List and filter mentors | Mentors tab filters by status and subject through `list_mentors()` |
| FR-08 | Book appointments | Appointments tab calls `book_appointment()`, which checks status, subject, availability, future time, and conflicts |
| FR-09 | View upcoming appointments | Appointments tab lists future scheduled sessions for a student or mentor |
| FR-10 | Cancel appointments | Appointments tab lets the mentor or student cancel a future scheduled session |
| FR-11 | Persist data | SQLAlchemy stores all records in `mentoring.db` and creates missing tables on startup |
| FR-12 | Display errors | The GUI shows validation and database problems in message boxes |
| FR-13 | Available-now view | Planned: the read-only queries in `mentors_available.py` are not yet exposed in the GUI |
| FR-14 | Attendance and next appointment | Planned: record attended/absent sessions and show each person's next appointment |
| FR-15 | Progress tracking | Planned: pre- and post-test scores and progress tracking |
| FR-16 | Web interface | Planned: a web interface on the same logic layer |
| FR-17 | Automatic cancellation on retirement | Planned: cancel a mentor's future appointments when they quit |

### 2.5 Input–Process–Output

| Input | Process | Output |
|---|---|---|
| Student ID, name, and email | Validate the ID and blank fields; insert the student | Student record appears in the Students table |
| Mentor ID and subjects | Confirm the student exists; normalize and store subjects | Mentor appears in the Mentors table with subjects |
| Mentor ID, weekday, start, and end | Validate the time range and check for overlapping windows | Availability window appears for the selected mentor |
| Mentee ID, mentor ID, subject, date, and time | Check IDs, mentor status, subject, availability, future time, and conflicts; save the appointment | Appointment record and confirmation dialog |
| Appointment ID and actor ID | Confirm the actor is the mentor or student and that the appointment can still be cancelled | Cancelled appointment disappears from the upcoming list |
| Mentor status or subject filter | Query mentors matching the filter | Filtered mentor table |

## 3. Object and Module Design

### 3.1 Class Structure

```text
QWidget (PyQt6)
├── StudentsTab
├── MentorsTab
├── AppointmentsTab
└── Window
    └── QTabWidget containing the three tabs

Base (SQLAlchemy DeclarativeBase)
├── Student
├── MentorProfile
├── MentorSpecialization
├── MentorAvailability
└── Appointment
```

**Explanation:** The GUI classes handle presentation and user events. The SQLAlchemy model classes represent stored records and relationships. The logic modules sit between them: they validate input, open database sessions, and return model objects to the tabs.

### 3.2 Class Responsibilities

| Class | Key attributes | Important methods | Responsibility |
|---|---|---|---|
| `Student` | `student_id`, `name`, `umindanao_email`, `created_at` | ORM mapping and relationship to `MentorProfile` | Person record |
| `MentorProfile` | `status`, `end_date`, `specialization`, `availability` | ORM relationships | Extra mentor data attached to a student |
| `MentorSpecialization` | `specialization` | ORM mapping | One subject taught by a mentor |
| `MentorAvailability` | `weekday`, `start_time`, `end_time` | ORM mapping | One repeating weekly availability window |
| `Appointment` | `mentor_id`, `student_id`, `subject`, `scheduled_at`, `status` | ORM relationships | One booked session |
| `StudentsTab` | Student table, ID/name/email fields | `refresh()`, `add_student()` | Student list and registration form |
| `MentorsTab` | Filter controls, mentor table, availability table | `refresh()`, `add_mentor()`, `set_subjects()`, `retire()`, `add_window()`, `remove_window()` | Mentor management and availability |
| `AppointmentsTab` | Booking form, lookup field, appointment table | `book()`, `refresh()`, `cancel()` | Booking, listing, and cancelling sessions |
| `Window` | Three tabs | `on_tab_changed()` | Main window and cross-tab refresh |

### 3.3 Model Classes and Objects

A class defines the structure and behavior of a type of object. SQLAlchemy model classes define table columns and relationships, while `__init__()` in the GUI classes initializes widgets and connects signals. The following excerpt shows a model class with a database constraint:

```python
class Student(Base):
    __tablename__ = "student"
    __table_args__ = (
        CheckConstraint(
            "length(student_id) = 6 AND student_id NOT GLOB '*[^0-9]*'",
            name="student_id_format",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[str] = mapped_column(String(6), unique=True)
    name: Mapped[str]
    umindanao_email: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    mentor_profile: Mapped["MentorProfile | None"] = relationship(
        back_populates="student"
    )
```

A `Student` object stores one person. When a mentor profile is attached, the same student can teach subjects and have availability windows. The relationship keeps the person record and the mentor record connected.

### 3.4 Data Structures

**List.** `WEEKDAYS` is an ordered list. A day's position is the integer stored in the database (Monday is 0), and the same numbering matches Python's `datetime.weekday()`.

```python
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
index = WEEKDAYS.index("Wed")   # 2
```

A list fits because the order is meaningful and the position doubles as the stored value.

**Tuple.** `normalize_subjects` returns a tuple of cleaned subject names.

```python
def normalize_subjects(subjects: list[str]) -> tuple[str, ...]:
    return tuple(sorted({s.strip().title() for s in subjects if s.strip()}))
```

A tuple fits because the result is a fixed, sorted snapshot that callers should not modify. The set inside it removes duplicates (`"math"` and `"Math "` collapse).

**Dictionary.** `set_mentor_subjects` builds a dictionary from subject name to database row, so it can compare the current subjects against the wanted ones.

```python
current = {row.specialization: row for row in profile.specialization}
for name, row in current.items():
    if name not in wanted:
        profile.specialization.remove(row)
```

A dictionary fits because the code needs to look up a row by its subject name, instead of scanning a list each time.

### 3.5 Separation of Responsibilities

`gui.py` handles user interaction. The logic modules take plain arguments, return model objects, and never create widgets. The GUI imports the logic modules and the error classes:

```python
from app.db import appointments, mentor_actions, student_actions
from app.db.appointments import APP_TZ, AppointmentError
from app.db.helpers import ServiceError, clean_student_id
```

The logic modules import `SessionLocal` from `engine.py` and the table classes from `models.py`. This separation means the rules live in one place and another interface can reuse them.

## 4. SQLite Database Design

### 4.1 Database Overview

**Database file:** `mentoring.db`

**Tables:** `student`, `mentor_profile`, `mentor_subject`, `mentor_availability`, `appointments`

A student may have zero or one mentor profile. A mentor profile may have multiple subjects and availability windows. An appointment refers to one mentor profile and one student.

```text
student (1) ───────── (0..1) mentor_profile
                                  ├── (many) mentor_subject
                                  └── (many) mentor_availability

student (1) ───────── (many) appointments
mentor_profile (1) ── (many) appointments
```

### 4.2 Data Dictionary

**Table: `student`**

| Column | SQLite type | Constraint | Purpose |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY | Internal row identifier |
| `student_id` | VARCHAR(6) | UNIQUE, NOT NULL, 6-digit check | School student number |
| `name` | TEXT | NOT NULL | Student name |
| `umindanao_email` | TEXT | NOT NULL | Contact email |
| `created_at` | DATETIME | Default current timestamp | Record creation time |

**Table: `mentor_profile`**

| Column | SQLite type | Constraint | Purpose |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY | Internal mentor identifier |
| `student_pk` | INTEGER | FOREIGN KEY, UNIQUE, NOT NULL | Student who is the mentor |
| `status` | TEXT | NOT NULL, default `active` | `active`, `quit`, or `graduated` |
| `end_date` | DATE | Nullable | Date the mentor stopped |

**Table: `mentor_subject`**

| Column | SQLite type | Constraint | Purpose |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY | Subject row identifier |
| `mentor_profile_id` | INTEGER | FOREIGN KEY, NOT NULL | Mentor who teaches the subject |
| `specialization` | TEXT | NOT NULL | Normalized subject name |

**Table: `mentor_availability`**

| Column | SQLite type | Constraint | Purpose |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY | Window identifier |
| `mentor_profile_id` | INTEGER | FOREIGN KEY, NOT NULL | Mentor who is available |
| `weekday` | INTEGER | 0–6 check | Monday is 0 |
| `start_time` | TIME | NOT NULL | Window start |
| `end_time` | TIME | NOT NULL, later than start | Window end, exclusive |

**Table: `appointments`**

| Column | SQLite type | Constraint | Purpose |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY | Appointment identifier |
| `mentor_id` | INTEGER | FOREIGN KEY, NOT NULL | Mentor profile |
| `student_id` | INTEGER | FOREIGN KEY, NOT NULL | Mentee student record |
| `subject` | TEXT | NOT NULL | Subject for the session |
| `scheduled_at` | DATETIME | NOT NULL | Stored as naive UTC |
| `status` | TEXT | `scheduled`, `attended`, `absent`, or `cancelled` | Appointment state |

### 4.3 Creating Tables

```python
DATABASE_PATH = os.getenv("MENTORING_DB", "mentoring.db")
engine = create_engine(f"sqlite:///{DATABASE_PATH}")
SessionLocal = sessionmaker(engine, expire_on_commit=False)

def init_db() -> None:
    Base.metadata.create_all(engine)
```

`init_db()` runs when the application starts. `create_all()` builds any missing tables without deleting existing rows. A connection listener also enables SQLite foreign-key enforcement:

```python
@event.listens_for(engine, "connect")
def _fk_on(dbapi_conn, _record):
    dbapi_conn.execute("PRAGMA foreign_keys = ON")
```

### 4.4 CRUD Operations

| Operation | Example function | Application feature |
|---|---|---|
| Create | `add_student()`, `add_mentor()`, `book_appointment()` | Add records |
| Read | `list_students()`, `list_mentors()`, `list_appointments()` | Populate tables |
| Update | `update_student()`, `set_mentor_subjects()`, `retire()`, `cancel_appointment()` | Edit records or status |
| Delete | `remove_availability()` | Remove an availability window |

The logic layer uses SQLAlchemy statements with bound parameters rather than building SQL strings. This prevents user input from being interpreted as SQL.

### 4.5 Transaction Handling

Each operation runs inside a short transaction:

```python
with SessionLocal() as session, session.begin():
    ...
```

The session closes when the block exits. A normal exit commits the changes; an exception rolls them back. This prevents a partial operation from being saved.

### 4.6 Database Error Handling

SQLite and SQLAlchemy can raise `IntegrityError` for duplicate or invalid records and `OperationalError` for locking or file-access problems. These are converted into readable `ServiceError` messages where possible. Errors that are not converted become message boxes with the error type and message instead of crashing the window.

## 5. PyQt GUI Design and Integration

### 5.1 Screen Layout

```text
+------------------------------------------------------------------+
| Mentoring Platform                                               |
+------------------------------------------------------------------+
| [ Students ] [ Mentors ] [ Appointments ]                        |
+------------------------------------------------------------------+
| Students tab                                                     |
| ID: [202401]  Name: [Ana Cruz]  Email: [ana@example.com]         |
| [Add student] [Refresh]                                          |
|                                                                  |
| ID     | Name      | Email             | Role                    |
| 202401 | Ana Cruz  | ana@example.com   | student                 |
+------------------------------------------------------------------+
```

> **Note:** This is a text mock-up, not a screenshot. Screenshots were not included in this submission.

The Mentors tab contains status and subject filters, a mentor table, subject controls, retirement buttons, and an availability table with day and time controls. The Appointments tab contains the booking form, a student-ID lookup, the upcoming-appointments table, and a cancel button.

### 5.2 GUI Components

| PyQt component | Purpose |
|---|---|
| `QWidget` | Base for the main window and each tab |
| `QTabWidget` | Switches between Students, Mentors, and Appointments |
| `QLineEdit` | Student ID, name, email, subject, and lookup fields |
| `QComboBox` | Mentor status filter and weekday selection |
| `QDateEdit` / `QTimeEdit` | Appointment date and time, and availability times |
| `QTableWidget` | Displays students, mentors, availability, and appointments |
| `QPushButton` | Add, refresh, filter, retire, book, and cancel actions |
| `QMessageBox` | Success, warning, confirmation, and database messages |
| `QFormLayout` / `QVBoxLayout` / `QHBoxLayout` | Organize labels, fields, and buttons |

### 5.3 Signals, Slots, and Event Handling

```python
class StudentsTab(QWidget):
    def __init__(self):
        ...
        add_btn = QPushButton("Add student")
        add_btn.clicked.connect(self.add_student)

    def add_student(self):
        ok, s = run(
            self,
            lambda: student_actions.add_student(
                self.id_edit.text(), self.name_edit.text(), self.email_edit.text()
            ),
        )
        if ok:
            info(self, f"Added {s.name} (student ID {s.student_id}).")
            for edit in (self.id_edit, self.name_edit, self.email_edit):
                edit.clear()
            self.refresh()
```

**Explanation:** Clicking **Add student** emits the `clicked` signal. PyQt calls `add_student()`, which reads the form, calls the logic layer through the `run()` helper, shows the result, clears the form on success, and refreshes the table.

### 5.4 Integration Workflow

1. The user enters data in a tab and clicks a button.
2. PyQt emits a signal and calls the connected slot.
3. The slot reads and converts the input values.
4. The logic module validates the request and opens a database session.
5. SQLAlchemy reads or writes the records and commits the transaction.
6. The tab refreshes its table or shows a success message.
7. Expected errors become warning dialogs; database errors become critical dialogs.

### 5.5 Cross-Tab Refresh and Error Dialogs

The main window reloads a tab when it is opened:

```python
def on_tab_changed(self, index):
    if index == 0:
        self.students_tab.refresh()
    elif index == 1:
        self.mentors_tab.refresh()
```

Making a student a mentor also refreshes the Students tab through the `on_change` callback. Errors are handled in one helper:

```python
def run(parent, action):
    try:
        return True, action()
    except (ServiceError, AppointmentError) as e:
        QMessageBox.warning(parent, type(e).__name__, str(e))
    except SQLAlchemyError as e:
        detail = getattr(e, "orig", None) or e
        QMessageBox.critical(parent, type(e).__name__, str(detail))
    return False, None
```

## 6. Implemented System Functions

### 6.1 Function Reference

| Function | Parameters | Returns | Purpose |
|---|---|---|---|
| `add_student` | `student_id, name, email` | `Student` | Validates and saves a new student; rejects a duplicate ID |
| `list_students` | `limit` (optional) | `list[Student]` | Lists students in insertion order |
| `update_student` | `student_id, *, name, email` | `Student` | Updates only the supplied fields |
| `list_mentors` | `status`, `subject` (optional) | `list[MentorProfile]` | Lists mentors with optional filters |
| `add_mentor` | `student_id, subjects` | `MentorProfile` | Makes an existing student a mentor |
| `set_mentor_subjects` | `student_id, subjects` | `MentorProfile` | Replaces a mentor's subjects |
| `retire` | `student_id, status` | `MentorProfile` | Marks a mentor as `quit` or `graduated` |
| `add_availability` | `student_id, weekday, start, end` | `MentorAvailability` | Adds a weekly window inside operating hours; rejects overlaps |
| `list_availability` | `student_id` | `list[MentorAvailability]` | Lists windows by weekday and start time |
| `remove_availability` | `student_id, window_id` | `None` | Removes one availability window |
| `book_appointment` | `mentee_student_id, mentor_student_id, subject, scheduled_at` | `Appointment` | Runs all booking checks and saves a scheduled appointment |
| `cancel_appointment` | `appointment_id, student_id` | `Appointment` | Cancels a future scheduled appointment |
| `list_appointments` | `student_id, limit` | `list[tuple[Appointment, str]]` | Lists upcoming sessions with the user's role |
| `list_available_now` | `subject` (optional) | `list[MentorProfile]` | Reads active mentors available at the current local time |
| `list_available_today` | none | `list[tuple[MentorProfile, list[MentorAvailability]]]` | Reads active mentors with windows today |
| `clean_student_id` | `student_id` | `str` | Trims and checks for exactly 6 ASCII digits |
| `normalize_subjects` | `subjects` | `tuple[str, ...]` | Trims, title-cases, de-duplicates, and sorts subjects |

### 6.2 Input Validation

This function stops bad IDs before any database work happens.

```python
def clean_student_id(student_id: str) -> str:
    cleaned = student_id.strip()
    valid = cleaned.isascii() and cleaned.isdigit()
    if not valid or len(cleaned) != STUDENT_ID_LENGTH:
        raise ServiceError(f"Student ID must be exactly {STUDENT_ID_LENGTH} digits.")
    return cleaned
```

It strips whitespace, requires ASCII digits only (so characters like Arabic-Indic digits are rejected), and checks the length. A failure raises `ServiceError`, which the GUI shows as a warning dialog.

### 6.3 Availability Overlap Check

`add_availability` compares the new window with each existing window on the same day.

```python
for w in profile.availability:
    if w.weekday == weekday and start < w.end_time and w.start_time < end:
        raise ServiceError("That window overlaps an existing one.")
```

Two windows overlap when each one starts before the other ends. Windows that only touch (one ends at 12:00, the next starts at 12:00) are allowed.

### 6.4 Operating-Hours Check

Availability must sit entirely inside the Skills Clinic's operating hours (8 AM to 9 PM). A window that starts before 8 AM or ends after 9 PM is rejected before it is saved.

```python
if start < CLOSED_UNTIL or end > CLOSED_FROM:
    raise ServiceError(
        "Availability must fall within operating hours; the Skills Clinic "
        "is closed from 9 PM to 8 AM."
    )
```

The end is exclusive, so 8:00-21:00 is allowed. `book_appointment` still checks closed hours independently to guard against older data.

## 7. Testing, Debugging, and Results

### 7.1 Test Environment

- Python version: 3.14.10
- GUI framework: PyQt6
- Database library: SQLAlchemy 2.x
- Test tools: pytest, pytest-qt
- Operating system: NixOS 27.05 (Linux 7.3.6-zen1, x86_64)
- SQLite database: temporary test database (production file: `mentoring.db`)
- Test date: December 10, 2026

### 7.2 Test Matrix

| Test ID | Test function | Scenario | Input or precondition | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|
| T1 | `test_students_tab.py::test_add_student_saves_and_clears_form` | Add a valid student | ID `202499`, name `New Person`, email `new@umindanao.edu`; click **Add student** | Information dialog: `Added New Person (student ID 202499).`; form cleared; row appears | Dialog matched; fields became empty; `202499` appeared in the table | PASS |
| T2 | `test_appointments_tab.py::test_book_appointment_from_form` | Book inside an availability window | Mentee `202401`, mentor `202400`, subject `math`, Monday `10:00`; click **Book appointment** | Dialog starts with `Booked appointment 1: Math on`; lookup filled with `202401`; one row | Dialog and lookup matched; one appointment row displayed | PASS |
| T3 | `test_appointments_tab.py::test_booking_outside_availability_is_refused` | Start time equals the window end | Same mentor and window; book at `12:00` | Warning contains `not available` | Warning displayed with `not available` | PASS |
| T4 | `test_appointments.py::test_start_of_window_is_allowed` | Start time equals the window start | `book(when=local_at(MONDAY, 9))` | Booking succeeds | `Appointment.status == "scheduled"` | PASS |
| T5 | `test_students_tab.py::test_add_student_with_bad_id_shows_warning_and_keeps_form` | Short student ID | ID `12`, name `Short Id`, email `s@x.edu` | Warning contains `exactly 6 digits`; form is not cleared | Warning shown; name field remained `Short Id` | PASS |
| T6 | `test_appointments.py::test_mentor_cannot_be_double_booked_by_another_mentee` | Double-booking a mentor | Book `202401` with mentor `202400`, then book `202402` at the same time | `AppointmentError` containing `already has a session` | Error raised with that message | PASS |
| T7 | `test_appointments_tab.py::test_third_party_sees_no_appointments_to_cancel` | Third-party cancellation | Appointment for `202401` and `202400`; lookup as `202402` | Empty upcoming table | No rows displayed | PASS |
| T8 | `test_mentors_tab.py::test_status_filter_limits_list` | Filter mentors by status | Retire `202400` as `quit`; set status filter to `quit`; click **Filter** | Only mentor `202400` is listed | Table contained only `202400` | PASS |
| T9 | `test_mentors_tab.py::test_add_overlapping_window_shows_warning` | Overlapping availability | Select mentor; click **Add window** with default Mon 09:00–12:00 against the fixture window | Warning contains `overlaps` | Warning displayed with `overlaps` | PASS |
| T10 | `test_db_constraints.py::test_student_id_format_is_enforced_by_check_constraint` | Database rejects a malformed student ID | Insert `Student(student_id="12ab34", ...)` | `IntegrityError` | `IntegrityError` raised | PASS |
| T11 | `test_db_constraints.py::test_foreign_keys_are_enforced` | Database rejects invalid foreign keys | Insert appointment with `mentor_id=999` and `student_id=999` | `IntegrityError` | `IntegrityError` raised | PASS |

**Automated test run:** `uv run pytest -q` → **118 passed, 2 xfailed**. The two expected failures mark known gaps: attendance marking and automatic cancellation of a retiring mentor's future appointments.

### 7.3 Debugging Observations

**1. `NoReferencedTableError`**

- **Symptom:** The program failed at startup with `NoReferencedTableError` when the tables were created.
- **Cause:** A foreign key pointed at a table named `students`, but the real table was named `student`.
- **Correction:** Corrected the foreign key so it references `student`.
- **Verification:** Ran the program again and `init_db()` created all tables without the error.

**2. `ArgumentError: __table_args__ value must be a tuple`**

- **Symptom:** Defining a model raised `ArgumentError` saying `__table_args__` must be a tuple.
- **Cause:** A single constraint was written without a trailing comma, so Python read it as a plain object instead of a one-item tuple.
- **Correction:** Added the trailing comma after the constraint.
- **Verification:** Ran the program again and the model loaded without the error.

**3. `OperationalError: no such table: student`**

- **Symptom:** The first run on a new machine failed with `no such table: student`.
- **Cause:** A check for whether the database file existed skipped `create_all`, but SQLite had already created an empty file, so the tables were never built.
- **Correction:** Removed the file-existence check so `init_db()` always calls `Base.metadata.create_all(engine)`.
- **Verification:** Deleted `mentoring.db` and used the Add student form (T1), which created the file and tables and saved the student.

## 8. Conclusion and Limitations

The application lets a coordinator register students and mentors, filter mentors, record weekly availability, and lets students book and cancel one-on-one appointments through a PyQt6 interface. The rules are enforced in one logic layer, and data persists between runs in a SQLite file.

**Limitations:**

- Appointments are one-on-one only; group sessions are not supported.
- Availability windows repeat weekly. One-off dates and time off are not supported.
- Each appointment is booked for a single specific date. Recurring weekly appointments are not supported.
- Double-booking is checked on the exact start time only. Session duration is not modelled.
- Times are entered in local time (Asia/Manila) and stored as UTC.
- The GUI has no login. It trusts the student ID typed in.
- The available-now queries exist in `mentors_available.py` but are not yet shown in the GUI.
- Attendance records, progress tracking, and a web interface are not yet implemented.
- A mentor's future appointments are not cancelled automatically when the mentor retires.

**Possible improvements:**

- Expose the available-now queries in the interface.
- Record attendance and show each person's next appointment.
- Add pre- and post-test scores and progress tracking.
- Add the planned web interface on the same logic layer.
- Cancel a mentor's future appointments automatically when they quit.

## 9. References

- Python documentation: `datetime`, `zoneinfo`, `sqlite3`. https://docs.python.org/3/
- SQLAlchemy 2.0 documentation. https://docs.sqlalchemy.org/
- Qt for Python / Riverbank Computing. *PyQt6 documentation*. https://www.riverbankcomputing.com/static/Docs/PyQt6/
- pytest documentation. https://docs.pytest.org/
- AI assistance: This report was drafted with help from Claude (Anthropic), based on the program's source code and design notes.

## Appendix A. Project Layout

```text
Final/
├── gui.py                      # PyQt6 tabs, main window, and event handlers
├── mentoring.db                # SQLite database file (created on first run)
├── app/
│   ├── main.py                 # GUI entry point
│   └── db/
│       ├── models.py           # SQLAlchemy table definitions
│       ├── engine.py           # engine, SessionLocal, init_db()
│       ├── helpers.py          # validation, lookups, ServiceError
│       ├── student_actions.py  # student operations
│       ├── mentor_actions.py   # mentor and availability operations
│       ├── mentors_available.py # read-only availability queries
│       └── appointments.py     # booking, cancelling, and listing
└── tests/
    ├── test_students_mentors.py
    ├── test_appointments.py
    ├── test_db_constraints.py
    └── gui/
        ├── test_students_tab.py
        ├── test_mentors_tab.py
        ├── test_appointments_tab.py
        ├── test_helpers.py
        └── test_main_window.py
```
