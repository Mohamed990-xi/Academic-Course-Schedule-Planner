from app.repositories.base import BaseRepository


class FavoriteRepository(BaseRepository):
    """Persistent, student-scoped course shortlist."""

    def course_exists(self, course_id):
        return self.connection.execute(
            'SELECT 1 FROM Courses WHERE course_id=?',
            (course_id,)
        ).fetchone() is not None

    def list_for_student(self, student_id):
        return self.connection.execute(
            """
            SELECT c.course_id, c.course_code, c.course_name,
                   c.credit_hours, f.created_at
            FROM CourseFavorites f JOIN Courses c USING(course_id)
            WHERE f.student_id=?
            ORDER BY c.course_code
            """,
            (student_id,)
        ).fetchall()

    def ids_for_student(self, student_id):
        return {
            row['course_id']
            for row in self.connection.execute(
                'SELECT course_id FROM CourseFavorites WHERE student_id=?',
                (student_id,)
            )
        }

    def add(self, student_id, course_id):
        return self.connection.execute(
            'INSERT OR IGNORE INTO CourseFavorites(student_id, course_id) VALUES (?,?)',
            (student_id, course_id)
        ).rowcount

    def remove(self, student_id, course_id):
        return self.connection.execute(
            'DELETE FROM CourseFavorites WHERE student_id=? AND course_id=?',
            (student_id, course_id)
        ).rowcount
