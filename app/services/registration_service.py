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