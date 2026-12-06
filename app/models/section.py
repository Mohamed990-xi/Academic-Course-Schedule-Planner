from app.db import get_db


# Retrieve course sections with their course and semester details
def sections(course_id=None):
    sql = (
        'SELECT s.*, c.course_code, c.course_name, c.credit_hours, '
        'm.semester_name, m.year '
        'FROM Sections s '
        'JOIN Courses c USING(course_id) '
        'JOIN Semesters m USING(semester_id)'
    )

    args = []

    # Filter sections if a specific course is selected
    if course_id is not None:
        sql += ' WHERE s.course_id=?'
        args.append(course_id)

    # Sort sections by year, course code, and section number
    return get_db().execute(
        sql + ' ORDER BY m.year DESC, c.course_code, s.section_number',
        args
    ).fetchall()