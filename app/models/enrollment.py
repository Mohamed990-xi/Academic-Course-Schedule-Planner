from app.db import get_db


def active_sections(student_id):
    """Return active enrollments with the course and semester details."""
    return get_db().execute(
        """
        SELECT e.enrollment_id, s.*, c.course_code, c.course_name,
               c.credit_hours, m.semester_name, m.year
        FROM Enrollments e
        JOIN Sections s USING(section_id)
        JOIN Courses c USING(course_id)
        JOIN Semesters m USING(semester_id)
        WHERE e.student_id = ? AND e.status = 'Active'
        ORDER BY m.year, s.start_time, c.course_code
        """,
        (student_id,)
    ).fetchall()
