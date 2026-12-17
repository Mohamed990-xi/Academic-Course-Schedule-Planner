from app.repositories.base import BaseRepository


class CourseRepository(BaseRepository):
    """Persistence operations for course records."""

    def search_courses(self, q='', credits='', sort='code'):
        sql = 'SELECT * FROM Courses WHERE (course_code LIKE ? OR course_name LIKE ?)'
        args = ['%' + q + '%'] * 2

        # Filter courses by credit hours
        if credits.isdigit():
            sql += ' AND credit_hours=?'
            args.append(int(credits))

        # Sort courses based on the selected option
        sql += ' ORDER BY ' + {
            'code': 'course_code',
            'title': 'course_name',
            'credits': 'credit_hours'
        }.get(sort, 'course_code')

        return self.connection.execute(sql, args).fetchall()

    def prerequisites(self, course_id):
        return self.connection.execute(
            'SELECT c.* FROM Courses c '
            'JOIN CoursePrerequisites p ON c.course_id=p.prerequisite_course_id '
            'WHERE p.course_id=?',
            (course_id,)
        ).fetchall()
