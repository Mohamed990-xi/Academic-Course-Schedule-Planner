from app.repositories.base import BaseRepository


class WaitlistRepository(BaseRepository):
    """Waitlist rows are monitoring requests, not reserved enrollments."""

    def entries_for_student(self, student_id):
        return self.connection.execute(
            """
            SELECT w.waitlist_id, w.section_id, w.joined_at,
                   c.course_code, c.course_name, s.section_number,
                   s.day, s.start_time, s.end_time,
                   s.capacity-s.enrolled_count AS available,
                   m.semester_name, m.year,
                   (SELECT COUNT(*) FROM SectionWaitlist q
                    WHERE q.section_id=w.section_id
                      AND q.waitlist_id<=w.waitlist_id) AS position
            FROM SectionWaitlist w
            JOIN Sections s USING(section_id)
            JOIN Courses c USING(course_id)
            JOIN Semesters m USING(semester_id)
            WHERE w.student_id=?
            ORDER BY w.waitlist_id
            """,
            (student_id,)
        ).fetchall()

    def section_ids_for_student(self, student_id):
        return {
            row['section_id']
            for row in self.connection.execute(
                'SELECT section_id FROM SectionWaitlist WHERE student_id=?',
                (student_id,)
            )
        }

    def section_label(self, section_id):
        return self.connection.execute(
            """
            SELECT c.course_code, s.section_number
            FROM Sections s JOIN Courses c USING(course_id)
            WHERE s.section_id=?
            """,
            (section_id,)
        ).fetchone()

    def students_for_section(self, section_id):
        return self.connection.execute(
            'SELECT student_id FROM SectionWaitlist WHERE section_id=? ORDER BY waitlist_id',
            (section_id,)
        ).fetchall()

    def has_entries(self, section_id):
        return self.connection.execute(
            'SELECT 1 FROM SectionWaitlist WHERE section_id=? LIMIT 1',
            (section_id,)
        ).fetchone() is not None

    def has_course_attempt(self, student_id, course_id, semester_id):
        return self.connection.execute(
            """
            SELECT 1 FROM Enrollments e JOIN Sections s USING(section_id)
            WHERE e.student_id=? AND s.course_id=? AND s.semester_id=?
              AND e.status IN ('Active', 'Completed') LIMIT 1
            """,
            (student_id, course_id, semester_id)
        ).fetchone() is not None

    def add(self, student_id, section_id):
        return self.connection.execute(
            'INSERT OR IGNORE INTO SectionWaitlist(student_id, section_id) VALUES (?,?)',
            (student_id, section_id)
        ).rowcount

    def cancel(self, student_id, section_id):
        return self.connection.execute(
            'DELETE FROM SectionWaitlist WHERE student_id=? AND section_id=?',
            (student_id, section_id)
        ).rowcount

    def clear_registered_course(self, student_id, section_id):
        # After registration, remove requests for the same course and term.
        return self.connection.execute(
            """
            DELETE FROM SectionWaitlist WHERE student_id=? AND section_id IN (
                SELECT s.section_id FROM Sections s
                JOIN Sections chosen
                  ON s.course_id=chosen.course_id AND s.semester_id=chosen.semester_id
                WHERE chosen.section_id=?
            )
            """,
            (student_id, section_id)
        ).rowcount
