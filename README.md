# Academic Course & Schedule Planner — Phase 5

Mohamed's baseline Phase 5 extension adds course dropping, graduation
progress, course recommendations, weekly timetable and PDF export.
Original Phase 4 features are retained. See [the Phase 5 module guide](MOHAMED_PHASE5_GUIDE.md)
for setup, design decisions, testing, Docker, and integration instructions.

Salma's Phase 5 extension adds official grade management, repeat-aware
academic records, graduation requirement management and academic review
requests. See [the Salma module guide](SALMA_PHASE5_GUIDE.md).

The Saeed module adds credit-weighted semester GPA, cumulative GPA,
saved-plan grade forecasts, and a semester-grouped transcript with PDF
export. See [the Saeed module guide](SAEED_PHASE5_GUIDE.md).

The three Phase 5 feature sets are included in this snapshot. Final
integration checks, NFR evidence and the consolidated report remain pending.

---

# Phase 4 — Learning Prototype

This project is a separate reference implementation covering
FR-01, FR-02, FR-06, FR-14, and FR-15.

It is intended for learning and development rather than direct
submission as a completed team project. Review the implementation
and follow the course rules when developing your own work.

## Running the Project

### Windows PowerShell

Run the following commands in a fresh project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m database.seed
python -m pytest -q
python run.py
```

Once the application starts, open:

http://127.0.0.1:5000/login

### Demo Accounts

| Account       | Email               | Password   |
|---------------|---------------------|------------|
| Student       | student@example.com | Student123 |
| Administrator | admin@example.com   | Admin123   |

These accounts are provided for demonstration purposes only.
Do not reuse real account credentials.

Set SECRET_KEY in the environment to keep sessions stable.
Otherwise, the application generates a new random secret key
each time the server restarts.

Do not overwrite an existing database. The sample registration
dates are based on the date of the first database initialization.

## Project Architecture

### Application Setup

The run.py file creates the Flask application.

The app/__init__.py file configures the application, registers
blueprints, manages session settings, and checks CSRF tokens
for POST requests.

### Database Management

The db.py file maintains one SQLite connection per application
context and enables foreign key constraints.

The connection is closed automatically when the application
context ends.

### Models

The models communicate with the database using parameterized
SQL queries.

User authentication only accesses predefined database tables.
Passwords are verified against their stored hashes using
Werkzeug.

### Controllers

Controllers handle HTTP requests, user roles, sessions,
and template rendering.

The student's ID is retrieved from the session instead of
being accepted directly from a submitted form.

### User Interface

Jinja templates display actual records retrieved from the database.

The CSS follows the navy, white, and turquoise color palette
from the design document. The interface includes a sidebar,
a split login page, a course catalog, and registration rules.

### GPA Calculation

The gpa_service.py file retrieves the latest completed and
graded attempt for each course.

It then calculates the student's credit-weighted cumulative GPA.

The grading scale and passing threshold are demonstration
assumptions and must be confirmed with the institution.

### Registration Validation

The validation_service.py file checks the following conditions
before allowing a student to register:

- The registration period is open.
- All required prerequisites have been passed.
- The selected section has available seats.
- The course is not already registered in the same semester.
- There are no overlapping class times.
- The student's credit limit is not exceeded.

Classes with adjacent meeting times are not considered
to have a timetable conflict.

### Registration Process

The registration_service.py file starts an immediate SQLite
write transaction before retrieving validation data.

Updating the available seats and creating the enrollment
record are handled within the same transaction.

If an error occurs, both operations are rolled back.

SQLite serializes write operations, which prevents two students
from successfully registering for the same last available seat,
provided that all database writers follow the same transaction
protocol.

### Database Schema and Testing

The schema.sql file contains the twelve tables defined in
the database design.

The seed.py file populates the database with fictional academic
records for demonstration.

Automated tests use separate temporary databases to avoid
affecting the main application database.

## Requirements Traceability

| Requirement | Implemented functionality |
|-------------|---------------------------|
| FR-01/02 | Login, logout, and role-based access |
| FR-06 | Course search, credit filtering, sorting, and details |
| FR-14/15 | Course registration and validation |

## Scope and Limitations

The following features are outside the scope of this
reference implementation:

- Administrator management.
- Semester planning.
- Course dropping.
- Password reset.
- Academic transcripts.
- Full GPA interface.

Administrator management and semester planning are assigned
to other team members.

Department and academic level are not included because they
are not defined in the original database schema.

The weekly schedule is displayed using lists and cards
instead of the complete timetable grid shown in the mockup.

The interface is based on the design document but is not
a pixel-identical implementation.

The sample registration dates, course information, program
credits, and grading scale still require confirmation.

## Testing and Verification

Python compilation and SQLite schema creation were checked.

However, Flask was unavailable in the creation environment,
so the pytest tests could not be executed.

The following tasks still need to be completed:

- Integration testing.
- Browser testing.
- Concurrent registration stress testing.
- Full non-functional requirements verification.

Run the automated tests locally before relying on the
implementation.

## Review Questions

1. Why are Flask blueprints used in this project?

2. Why are passwords hashed instead of encrypted?

3. Why must user roles be checked on the server side?

4. Why are parameterized SQL queries used?

5. Why does the registration transaction start before
   checking section capacity?

6. What happens if inserting an enrollment record fails?

7. How does the latest completed grade replace a student's
   previous attempt when calculating CGPA?

Explain each answer using the relevant function in the
source code.

Demonstrate both a successful registration and a registration
that is rejected by the validation service.