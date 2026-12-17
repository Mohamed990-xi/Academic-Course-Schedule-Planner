from app.repositories.base import BaseRepository


class ReportRepository(BaseRepository):
    """Aggregate section-level figures, without exposing student records."""

    def enrollment_rows(self, semester_id=None, course_id=None):
        sql = """
            WITH enrollment_counts AS (
                SELECT section_id,
                       SUM(CASE WHEN status='Active' THEN 1 ELSE 0 END) AS active,
                       SUM(CASE WHEN status='Completed' THEN 1 ELSE 0 END) AS completed,
                       SUM(CASE WHEN status='Dropped' THEN 1 ELSE 0 END) AS dropped
                FROM Enrollments GROUP BY section_id
            ), wait_counts AS (
                SELECT section_id, COUNT(*) AS waiting
                FROM SectionWaitlist GROUP BY section_id
            )
            SELECT s.section_id, c.course_code, c.course_name, s.section_number,
                   m.semester_name, m.year, s.capacity, s.enrolled_count,
                   s.capacity-s.enrolled_count AS available,
                   COALESCE(e.active,0) AS active,
                   COALESCE(e.completed,0) AS completed,
                   COALESCE(e.dropped,0) AS dropped,
                   COALESCE(w.waiting,0) AS waiting
            FROM Sections s JOIN Courses c USING(course_id)
            JOIN Semesters m USING(semester_id)
            LEFT JOIN enrollment_counts e USING(section_id)
            LEFT JOIN wait_counts w USING(section_id)
            WHERE (? IS NULL OR s.semester_id=?)
              AND (? IS NULL OR s.course_id=?)
            ORDER BY m.year DESC, m.semester_name, c.course_code, s.section_number
        """
        return self.connection.execute(
            sql,
            (semester_id, semester_id, course_id, course_id)
        ).fetchall()
