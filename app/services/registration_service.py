from datetime import datetime

from app.db import get_db
from app.services.validation_service import validate


# Register a student in a course section
def register(student_id, section_id):
    db = get_db()

    try:
        db.execute('BEGIN IMMEDIATE')

        # Retrieve the selected section and its credit hours
        section = db.execute(
            'SELECT s.*, c.credit_hours '
            'FROM Sections s '
            'JOIN Courses c USING(course_id) '
            'WHERE section_id=?',
            (section_id,)
        ).fetchone()

        # Check registration requirements
        errors = validate(student_id, section) if section else ['Section not found.']

        if errors:
            db.rollback()
            return errors

        # Reserve a seat if the section has available capacity
        changed = db.execute(
            'UPDATE Sections '
            'SET enrolled_count=enrolled_count+1 '
            'WHERE section_id=? AND enrolled_count<capacity',
            (section_id,)
        ).rowcount

        if changed != 1:
            db.rollback()
            return ['Section is full.']

        # Create the student's enrollment record
        db.execute(
            'INSERT INTO Enrollments(student_id, section_id) VALUES (?, ?)',
            (student_id, section_id)
        )

        db.commit()
        return []

    except Exception:
        # Undo changes if an unexpected error occurs
        db.rollback()
        raise


def drop_enrollment(student_id, enrollment_id):
    """Drop a student's active enrollment and release its seat together."""
    db = get_db()

    try:
        db.execute('BEGIN IMMEDIATE')

        enrollment = db.execute(
            """
            SELECT e.section_id, s.semester_id
            FROM Enrollments e
            JOIN Sections s USING(section_id)
            WHERE e.enrollment_id = ?
              AND e.student_id = ?
              AND e.status = 'Active'
            """,
            (enrollment_id, student_id)
        ).fetchone()

        if enrollment is None:
            db.rollback()
            return ['Active enrollment not found.']

        period = db.execute(
            """
            SELECT start_datetime, end_datetime
            FROM AddDropPeriods
            WHERE semester_id = ?
            """,
            (enrollment['semester_id'],)
        ).fetchone()

        now = datetime.now()
        if not period or not (
            datetime.fromisoformat(period['start_datetime'])
            <= now
            <= datetime.fromisoformat(period['end_datetime'])
        ):
            db.rollback()
            return ['Add/Drop period is closed.']

        updated = db.execute(
            """
            UPDATE Enrollments
            SET status = 'Dropped'
            WHERE enrollment_id = ? AND student_id = ?
              AND status = 'Active'
            """,
            (enrollment_id, student_id)
        )

        if updated.rowcount != 1:
            db.rollback()
            return ['Unable to drop enrollment.']

        released = db.execute(
            """
            UPDATE Sections
            SET enrolled_count = enrolled_count - 1
            WHERE section_id = ? AND enrolled_count > 0
            """,
            (enrollment['section_id'],)
        )

        if released.rowcount != 1:
            db.rollback()
            return ['Unable to release the section seat.']

        db.commit()
        return []

    except Exception:
        db.rollback()
        raise
