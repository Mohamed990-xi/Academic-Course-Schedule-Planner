from app.repositories.base import BaseRepository


class EnrollmentRepository(BaseRepository):
    """Persistence operations for enrollment records."""

    def active_sections(self, student_id):
        """Return active enrollments with the course and semester details."""
        return self.connection.execute(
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

    def section_for_registration(self, section_id):
        return self.connection.execute(
            'SELECT s.*, c.credit_hours FROM Sections s '
            'JOIN Courses c USING(course_id) WHERE section_id=?',
            (section_id,)
        ).fetchone()

    def reserve_seat(self, section_id):
        return self.connection.execute(
            'UPDATE Sections SET enrolled_count=enrolled_count+1 '
            'WHERE section_id=? AND enrolled_count<capacity',
            (section_id,)
        ).rowcount

    def release_seat(self, section_id):
        return self.connection.execute(
            'UPDATE Sections SET enrolled_count=enrolled_count-1 '
            'WHERE section_id=? AND enrolled_count>0',
            (section_id,)
        ).rowcount

    def create_enrollment(self, student_id, section_id):
        self.connection.execute(
            'INSERT INTO Enrollments(student_id, section_id) VALUES (?, ?)',
            (student_id, section_id)
        )

    def active_enrollment(self, student_id, enrollment_id):
        return self.connection.execute(
            """
            SELECT e.section_id, s.semester_id
            FROM Enrollments e JOIN Sections s USING(section_id)
            WHERE e.enrollment_id=? AND e.student_id=?
              AND e.status='Active'
            """,
            (enrollment_id, student_id)
        ).fetchone()

    def mark_dropped(self, student_id, enrollment_id):
        return self.connection.execute(
            """
            UPDATE Enrollments SET status='Dropped'
            WHERE enrollment_id=? AND student_id=? AND status='Active'
            """,
            (enrollment_id, student_id)
        ).rowcount

    def completed_in_semester(self, student_id, course_id, semester_id):
        return self.connection.execute(
            """
            SELECT 1 FROM Enrollments e JOIN Sections s USING(section_id)
            WHERE e.student_id=? AND s.course_id=? AND s.semester_id=?
              AND e.status='Completed' LIMIT 1
            """,
            (student_id, course_id, semester_id)
        ).fetchone() is not None

    def registration_period(self, semester_id):
        return self.connection.execute(
            'SELECT * FROM AddDropPeriods WHERE semester_id=?',
            (semester_id,)
        ).fetchone()
