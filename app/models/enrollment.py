from app.db import get_db


# Retrieve the student's active course enrollments
def active_sections(student_id):
    return get_db().execute(
        "SELECT s.*, c.course_code, c.course_name, c.credit_hours "
        "FROM Enrollments e "
        "JOIN Sections s USING(section_id) "
        "JOIN Courses c USING(course_id) "
        "WHERE e.student_id=? AND e.status='Active'",
        (student_id,)
    ).fetchall()