"""Optional sample academic history for the demo student.

Run only on a demonstration database. This does not replace grades or
overwrite existing attempts. It does not create active enrollments.
"""
from datetime import datetime

from app import create_app
from app.db import get_db
from database.seed import seed


def add_demo_history():
    db = get_db()
    seed()

    student = db.execute(
        "SELECT student_id FROM Students WHERE email='student@example.com'"
    ).fetchone()

    if student is None:
        raise ValueError('Demo student not found.')

    year = datetime.now().year - 1

    with db:
        db.execute('BEGIN IMMEDIATE')
        db.execute(
            "INSERT OR IGNORE INTO Semesters(semester_name, year) VALUES('Spring', ?)",
            (year,)
        )

        semester = db.execute(
            "SELECT semester_id FROM Semesters WHERE semester_name='Spring' AND year=?",
            (year,)
        ).fetchone()

        for course_code, grade in [('CSAI101', 'A'), ('MATH101', 'B')]:
            course = db.execute(
                'SELECT course_id FROM Courses WHERE course_code=?',
                (course_code,)
            ).fetchone()

            if course is None:
                continue

            exists = db.execute(
                """
                SELECT 1 FROM Enrollments e
                JOIN Sections s USING(section_id)
                WHERE e.student_id=? AND s.course_id=?
                """,
                (student['student_id'], course['course_id'])
            ).fetchone()

            if exists:
                continue

            db.execute(
                """
                INSERT OR IGNORE INTO Sections(
                    course_id, semester_id, section_number, capacity,
                    enrolled_count, day, start_time, end_time
                )
                VALUES (?, ?, 1, 20, 0, 'Thursday', '09:00', '10:30')
                """,
                (course['course_id'], semester['semester_id'])
            )

            section = db.execute(
                """
                SELECT section_id FROM Sections
                WHERE course_id=? AND semester_id=? AND section_number=1
                """,
                (course['course_id'], semester['semester_id'])
            ).fetchone()

            db.execute(
                """
                INSERT INTO Enrollments(student_id, section_id, status, grade)
                VALUES (?, ?, 'Completed', ?)
                """,
                (student['student_id'], section['section_id'], grade)
            )


if __name__ == '__main__':
    with create_app().app_context():
        add_demo_history()
        print('Optional demonstration history initialized.')
