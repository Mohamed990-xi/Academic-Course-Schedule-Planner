from app import create_app
from app.db import get_db
from config import BASE_DIR
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta


# Populate the database with sample academic data
def seed():
    db = get_db()

    # Initialize the database schema
    db.executescript(
        (BASE_DIR / 'database/schema.sql').read_text()
    )

    # Add the academic program
    db.execute(
        "INSERT OR IGNORE INTO AcademicPrograms "
        "VALUES(1, 'Computer Science and AI', 140)"
    )

    # Create a demo student account
    db.execute(
        'INSERT OR IGNORE INTO Students VALUES(1, ?, ?, ?, 1)',
        (
            'Demo Student',
            'student@example.com',
            generate_password_hash('Student123')
        )
    )

    # Create a demo administrator account
    db.execute(
        'INSERT OR IGNORE INTO Administrators VALUES(1, ?, ?, ?)',
        (
            'Demo Administrator',
            'admin@example.com',
            generate_password_hash('Admin123')
        )
    )

    # Add sample courses
    db.executemany(
        'INSERT OR IGNORE INTO Courses VALUES(?, ?, ?, ?)',
        [
            (1, 'CSAI101', 'Introduction to Programming', 3),
            (2, 'CSAI203', 'Software Engineering', 3),
            (3, 'MATH101', 'Calculus I', 4),
            (4, 'MATH102', 'Linear Algebra', 3)
        ]
    )

    # Set Introduction to Programming as a prerequisite for Software Engineering
    db.execute(
        'INSERT OR IGNORE INTO CoursePrerequisites VALUES(2, 1)'
    )

    # Create the Fall semester for the current year
    now = datetime.now()

    db.execute(
        "INSERT OR IGNORE INTO Semesters VALUES(1, 'Fall', ?)",
        (now.year,)
    )

    # Set the registration period
    db.execute(
        'INSERT OR IGNORE INTO AddDropPeriods VALUES(1, 1, ?, ?)',
        (
            (now - timedelta(days=1)).isoformat(),
            (now + timedelta(days=30)).isoformat()
        )
    )

    # Add course sections with their capacities and meeting times
    db.executemany(
        'INSERT OR IGNORE INTO Sections VALUES(?, ?, 1, 1, ?, 0, ?, ?, ?)',
        [
            (1, 1, 20, 'Sunday', '09:00', '10:30'),
            (2, 2, 20, 'Monday', '11:00', '12:30'),
            (3, 3, 1, 'Sunday', '09:30', '11:00'),
            (4, 4, 20, 'Tuesday', '10:00', '11:30')
        ]
    )

    # Save all changes to the database
    db.commit()


# Run the seed function directly
if __name__ == '__main__':
    with create_app().app_context():
        seed()