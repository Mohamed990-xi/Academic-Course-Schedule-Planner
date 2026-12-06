"""Transactional draft planning, independent of official registration."""
from app.db import get_db
from app.models.plan import get_draft


def save_draft(student_id, semester_id, section_ids, plan_id=None):
    db = get_db()
    try:
        semester_id = int(semester_id)
        section_ids = [int(value) for value in section_ids]
    except (TypeError, ValueError):
        raise ValueError('Invalid semester or section selection.') from None

    with db:
        db.execute('BEGIN IMMEDIATE')
        if not db.execute(
            'SELECT 1 FROM Semesters WHERE semester_id = ?', (semester_id,)
        ).fetchone():
            raise ValueError('Semester does not exist.')

        if plan_id is not None:
            draft = get_draft(student_id, plan_id)
            if draft is None or draft['semester_id'] != semester_id:
                raise ValueError('Draft not found or semester cannot be changed.')

        courses = set()
        for section_id in section_ids:
            section = db.execute(
                'SELECT course_id FROM Sections WHERE section_id = ? '
                'AND semester_id = ?', (section_id, semester_id)
            ).fetchone()
            if section is None:
                raise ValueError('A selected section is no longer available in this semester.')
            if section['course_id'] in courses:
                raise ValueError('Select only one section per course.')
            courses.add(section['course_id'])

        if plan_id is None:
            cursor = db.execute(
                'INSERT INTO SemesterPlans (student_id, semester_id) VALUES (?, ?)',
                (student_id, semester_id),
            )
            plan_id = cursor.lastrowid
        else:
            db.execute('DELETE FROM PlanItems WHERE plan_id = ?', (plan_id,))

        db.executemany(
            'INSERT INTO PlanItems (plan_id, section_id) VALUES (?, ?)',
            [(plan_id, section_id) for section_id in section_ids],
        )
    return plan_id
