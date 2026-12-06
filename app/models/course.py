from app.db import get_db


def search_courses(q='', credits='', sort='code'):

    # Search by course code or course name
    sql = 'SELECT * FROM Courses WHERE (course_code LIKE ? OR course_name LIKE ?)'
    args = ['%' + q + '%'] * 2

    # Filter by credit hours if provided
    if credits.isdigit():
        sql += ' AND credit_hours=?'
        args.append(int(credits))

    # Sort courses based on the selected option
    sql += ' ORDER BY ' + {
        'code': 'course_code',
        'title': 'course_name',
        'credits': 'credit_hours'
    }.get(sort, 'course_code')

    return get_db().execute(sql, args).fetchall()


def prerequisites(course_id):

    # Get the prerequisites of the selected course
    return get_db().execute(
        'SELECT c.* FROM Courses c '
        'JOIN CoursePrerequisites p '
        'ON c.course_id=p.prerequisite_course_id '
        'WHERE p.course_id=?',
        (course_id,)
    ).fetchall()