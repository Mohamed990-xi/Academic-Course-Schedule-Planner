from app.db import get_db


def list_semesters():
    return get_db().execute(
        'SELECT * FROM Semesters ORDER BY year DESC, semester_name'
    ).fetchall()


def list_drafts(student_id):
    return get_db().execute(
        '''SELECT p.plan_id, p.created_date, s.semester_name, s.year
           FROM SemesterPlans p
           JOIN Semesters s ON s.semester_id = p.semester_id
           WHERE p.student_id = ? AND p.status = 'Draft'
           ORDER BY p.plan_id DESC''',
        (student_id,)
    ).fetchall()


def list_sections(semester_id):
    return get_db().execute(
        '''SELECT s.*, c.course_code, c.course_name, c.credit_hours
           FROM Sections s JOIN Courses c ON c.course_id = s.course_id
           WHERE s.semester_id = ?
           ORDER BY c.course_code, s.section_number''',
        (semester_id,)
    ).fetchall()


def get_draft(student_id, plan_id):
    return get_db().execute(
        "SELECT * FROM SemesterPlans WHERE plan_id = ? "
        "AND student_id = ? AND status = 'Draft'",
        (plan_id, student_id),
    ).fetchone()


def selected_sections(plan_id):
    return [row['section_id'] for row in get_db().execute(
        'SELECT section_id FROM PlanItems WHERE plan_id = ?', (plan_id,)
    )]
