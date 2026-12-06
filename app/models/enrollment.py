from app.db import get_db


def active_sections(student_id):

    # Get all active course registrations for the student
    return get_db().execute(
        "SELECT s.*, c.course_code, c.course_name, c.credit_hours "
        "FROM Enrollments e "
        "JOIN Sections s USING(section_id) "
        "JOIN Courses c USING(course_id) "
        "WHERE e.student_id=? AND e.status='Active'",
        (student_id,)
    ).fetchall()