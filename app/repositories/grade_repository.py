from app.repositories.base import BaseRepository


class GradeRepository(BaseRepository):
    """Persistence operations for grade records."""

    def official_attempts(self, student_id):
        """Return graded attempts in academic semester order, without deduplication."""
        return self.connection.execute(
            """
            SELECT e.enrollment_id, e.grade, e.student_id, e.section_id,
                   c.course_id, c.course_code, c.course_name, c.credit_hours,
                   m.semester_id, m.semester_name, m.year
            FROM Enrollments e
            JOIN Sections s USING(section_id)
            JOIN Courses c USING(course_id)
            JOIN Semesters m USING(semester_id)
            WHERE e.student_id = ? AND e.status = 'Completed'
              AND e.grade IS NOT NULL
            ORDER BY m.year,
                     CASE m.semester_name
                         WHEN 'Spring' THEN 1
                         WHEN 'Summer' THEN 2
                         WHEN 'Fall' THEN 3
                         ELSE 0
                     END,
                     e.enrollment_id
            """,
            (student_id,)
        ).fetchall()

    def grade_records(self, student_id=None):
        """List official enrollment records, including ungraded and dropped rows."""
        sql = """
            SELECT e.enrollment_id, e.student_id, e.status, e.grade,
                   st.name AS student_name, st.email,
                   c.course_id, c.course_code, c.course_name, c.credit_hours,
                   s.section_number, m.semester_id, m.semester_name, m.year
            FROM Enrollments e
            JOIN Students st USING(student_id)
            JOIN Sections s USING(section_id)
            JOIN Courses c USING(course_id)
            JOIN Semesters m USING(semester_id)
        """
        values = []

        if student_id is not None:
            sql += ' WHERE e.student_id = ?'
            values.append(student_id)

        sql += """
            ORDER BY m.year,
                     CASE m.semester_name
                         WHEN 'Spring' THEN 1
                         WHEN 'Summer' THEN 2
                         WHEN 'Fall' THEN 3
                         ELSE 0
                     END,
                     e.enrollment_id
        """

        return self.connection.execute(sql, values).fetchall()

    def enrollment_for_grading(self, enrollment_id):
        return self.connection.execute(
            """
            SELECT enrollment_id, section_id, student_id, status, grade
            FROM Enrollments
            WHERE enrollment_id = ?
            """,
            (enrollment_id,)
        ).fetchone()

    def mark_completed(self, enrollment_id, grade):
        return self.connection.execute(
            """
            UPDATE Enrollments
            SET grade = ?, status = 'Completed'
            WHERE enrollment_id = ?
              AND status IN ('Active', 'Completed')
            """,
            (grade, enrollment_id)
        ).rowcount

    def students(self):
        return self.connection.execute(
            'SELECT student_id, name, email FROM Students ORDER BY name, student_id'
        ).fetchall()

    def programs(self):
        return self.connection.execute(
            """
            SELECT program_id, program_name, required_graduation_credits
            FROM AcademicPrograms
            ORDER BY program_name
            """
        ).fetchall()

    def save_graduation_credits(self, program_id, credits):
        return self.connection.execute(
            """
            UPDATE AcademicPrograms
            SET required_graduation_credits = ?
            WHERE program_id = ?
            """,
            (credits, program_id)
        ).rowcount

    def transcript_identity(self, student_id):
        """Public academic identity for the owner's transcript (no credentials)."""
        return self.connection.execute(
            """
            SELECT s.student_id, s.name, p.program_name
            FROM Students s
            JOIN AcademicPrograms p USING(program_id)
            WHERE s.student_id = ?
            """,
            (student_id,)
        ).fetchone()
