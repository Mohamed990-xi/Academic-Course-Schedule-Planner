# Phase 4 – Learning Prototype

This prototype is a separate reference implementation covering FR-01, FR-02, FR-06, FR-14, and FR-15. It is intended for learning and testing rather than as a final team submission. Review the implementation and develop your own work according to the course requirements.

## Getting Started

### Windows PowerShell

Open PowerShell in a fresh project folder and run the following commands:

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

| Account | Email | Password |
|---|---|---|
| Student | student@example.com | Student123 |
| Administrator | admin@example.com | Admin123 |

These accounts are for demonstration purposes only. Do not reuse real account credentials.

Set `SECRET_KEY` as an environment variable to maintain stable sessions between application restarts. Otherwise, the application generates a new random key each time it starts.

Use a fresh database rather than overwriting an existing one. The sample registration dates are generated relative to the first database initialization.

## Application Architecture

### Application Setup

The `run.py` file creates the Flask application. The `app/__init__.py` file handles application configuration, blueprint registration, session management, and CSRF validation for POST requests.

### Database Management

The `db.py` module manages SQLite connections. It maintains one connection per application context, enables foreign key constraints, and automatically closes the connection when the context ends.

### Models

The models communicate with the database using parameterized SQL queries. The user model restricts account lookups to predefined tables and uses Werkzeug to verify password hashes.

### Controllers

The controllers handle HTTP requests, role-based access, sessions, and template rendering. The student ID is retrieved from the authenticated session rather than from submitted form data.

### User Interface

Jinja templates display records retrieved from the database. The CSS follows the navy, white, and turquoise color palette specified in the design document.

The interface includes a sidebar, a split login page, a course catalog, and a registration page displaying the academic registration rules.

### GPA Calculation

The `gpa_service.py` module selects the latest completed and graded attempt for each course. It then calculates the cumulative GPA using a credit-weighted average.

The grading scale and passing threshold are demonstration assumptions that require confirmation against the university's official academic regulations.

### Registration Validation

The `validation_service.py` module checks the following conditions before allowing registration:

- Whether the registration period is open.
- Whether the student has passed the required prerequisites.
- Whether the selected section has available seats.
- Whether the student has already registered for the course during the same semester.
- Whether the selected section conflicts with the student's existing timetable.
- Whether registration would exceed the student's allowed credit limit.

Classes with adjacent time intervals are not considered overlapping.

### Registration Transactions

The `registration_service.py` module starts an immediate SQLite write transaction before retrieving and validating registration information.

Updating the section's enrollment count and inserting the student's enrollment record are performed within the same transaction. If either operation fails, the transaction is rolled back.

SQLite serializes write transactions, preventing two students from successfully claiming the same remaining seat, provided that all database writers follow the same transaction approach.

### Database Schema and Testing

The `schema.sql` file contains the twelve tables defined in the database design.

The `seed.py` script populates the database with fictional students, administrators, courses, semesters, and sections for demonstration.

Automated tests use separate temporary databases to avoid modifying the main application database.

## Functional Requirements Traceability

| Requirement | Implemented functionality |
|---|---|
| FR-01 | User login and authentication |
| FR-02 | Logout and role-based access control |
| FR-06 | Course search, credit filtering, sorting, and course details |
| FR-14 | Course registration |
| FR-15 | Registration validation and academic restrictions |

## Current Limitations

Administrator management and semester planning are assigned to other team members and are not implemented in this prototype.

The following features are also outside the current implementation:

- Course dropping.
- Password reset.
- Academic transcripts.
- A complete GPA interface.
- Department and academic-level filtering.

Department and academic-level filtering were omitted because the corresponding attributes are not included in the original database design.

The weekly schedule is displayed using lists and cards rather than the complete timetable grid shown in the design mockups. The interface follows the general design but is not pixel-identical.

The demonstration courses, registration dates, graduation credit requirements, and grading scale still require institutional confirmation.

Python compilation and SQL schema creation were checked during the original development process. However, pytest could not be executed in the original development environment because Flask was unavailable.

Integration testing, browser testing, concurrent registration stress testing, and complete non-functional requirement verification are still outstanding.

Run the automated tests locally before relying on the implementation.

## Review and Discussion Questions

Before demonstrating the application, make sure you can answer the following questions:

1. Why are Flask blueprints used in this project?
2. Why are passwords hashed instead of encrypted?
3. Why must user roles be checked on the server side?
4. Why are parameterized SQL queries used?
5. Why does the registration transaction begin before checking section capacity?
6. What happens if the enrollment insertion fails after updating the section capacity?
7. How does the GPA calculation replace an older course attempt with the latest completed attempt?

Support each answer by referring to the relevant function in the implementation. During the demonstration, show both a successful course registration and a rejected registration to explain how the validation rules work.