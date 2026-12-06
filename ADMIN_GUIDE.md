# Administration Extension — Development Prototype

This extension was developed using the supplied Phase 4 rebuild ZIP file,
rather than a fresh checkout from GitHub. The existing database schema
was kept unchanged.

## Implemented Requirements

- FR-03: Course creation, viewing, editing, and deletion.
- FR-04: Section management, capacity control, and course prerequisites.
- FR-17: Management of semester registration and Add/Drop periods.

The student registration module continues to use the same database
tables. SQLite prevents the deletion of courses and sections that
are referenced by other records.

Semester creation, grade management, review decisions, course dropping,
and semester planning are outside the scope of this extension.

The administrator dashboard is based on Figure 17 from Phase 3. It
includes summary cards, recent requests, and quick actions. Modules
that have not been implemented are not linked in the navigation.

The interface follows the original design as a reference rather than
an exact visual copy. Registration periods use the local server time.

## Running the Application

Run the project in a separate folder to avoid affecting existing
team files.

1. Create a virtual environment:

       python -m venv .venv

2. Activate the virtual environment.

3. Install the required dependencies:

       python -m pip install -r requirements.txt

4. Initialize the database with sample data:

       python -m database.seed

5. Run the tests:

       python -m pytest -q

6. Start the application:

       python run.py

### Demo Administrator Account

- Email: admin@example.com
- Password: Admin123

Use a fresh local database for testing. Avoid reseeding a live
database after deleting demonstration records.

## Implementation Details

The controller checks the user's role and handles incoming POST
requests. Forms are protected by the application's global CSRF check.

The model uses predefined table and field names, along with
parameterized SQL values.

The service layer validates user input and uses BEGIN IMMEDIATE
transactions to coordinate database writes with student registration.

Foreign key constraints prevent orphaned records, while a recursive
CTE checks for circular prerequisite relationships.

Section capacity cannot be reduced below the recorded active
enrollment count. Registration period start and end values are
stored as ISO-formatted local datetimes.

All administrator templates extend the existing shared layout
to maintain a consistent interface.

## Integration

Review and test the extension before integrating it into the main
team project.

### Modified Files

- app/__init__.py
- app/controllers/auth_controller.py
- app/templates/base.html
- app/static/css/style.css

### New Files

- app/models/admin.py
- app/services/admin_service.py
- app/controllers/admin_controller.py
- app/templates/admin/*
- tests/test_admin.py
- ADMIN_GUIDE.md

Avoid overwriting unrelated changes made by other team members.
Make sure individual contributions are attributed accurately
and follow the course's AI usage rules.

## Validation and Testing

Python syntax and the SQLite database schema were checked during
development.

Flask was unavailable in the generation environment, so runtime
tests could not be executed. Full application testing is still
required before integration.