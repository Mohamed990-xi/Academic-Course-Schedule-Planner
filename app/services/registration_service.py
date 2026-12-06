from app.db import get_db
from app.services.validation_service import validate


# Register a student in a section, returns a list of errors (empty = success)
def register(student_id, section_id):
    db = get_db()

    try:
        # take the write lock first so two students cannot take the last seat
        db.execute('BEGIN IMMEDIATE')

        section = db.execute(
            'SELECT s.*, c.credit_hours FROM Sections s '
            'JOIN Courses c USING(course_id) '
            'WHERE s.section_id=?',
            (section_id,)
        ).fetchone()

        if section is None:
            db.rollback()
            return ['Section not found.']

        errors = validate(student_id, section)
        if errors:
            db.rollback()
            return errors

        # reserve the seat
        updated = db.execute(
            'UPDATE Sections SET enrolled_count=enrolled_count+1 '
            'WHERE section_id=? AND enrolled_count<capacity',
            (section_id,)
        ).rowcount

        if updated != 1:
            db.rollback()
            return ['Section is full.']

        db.execute(
            'INSERT INTO Enrollments(student_id, section_id) VALUES (?, ?)',
            (student_id, section_id)
        )

        db.commit()
        return []

    except Exception:
        db.rollback()
        raise
