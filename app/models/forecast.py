from app.db import get_db
from app.models.plan import get_draft


def forecast_draft(student_id, plan_id):
    """Return only a draft owned by the authenticated student."""
    draft = get_draft(student_id, plan_id)

    if draft is None:
        return None

    semester = get_db().execute(
        """
        SELECT semester_id, semester_name, year
        FROM Semesters
        WHERE semester_id = ?
        """,
        (draft['semester_id'],)
    ).fetchone()

    courses = get_db().execute(
        """
        SELECT c.course_id, c.course_code, c.course_name,
               c.credit_hours, s.section_number
        FROM PlanItems p
        JOIN SemesterPlans d USING(plan_id)
        JOIN Sections s ON s.section_id = p.section_id
        JOIN Courses c ON c.course_id = s.course_id
        WHERE p.plan_id = ?
          AND d.student_id = ?
          AND d.status = 'Draft'
          AND s.semester_id = d.semester_id
        ORDER BY c.course_code, c.course_id
        """,
        (plan_id, student_id)
    ).fetchall()

    return {'plan_id': plan_id, 'semester': semester, 'courses': courses}
