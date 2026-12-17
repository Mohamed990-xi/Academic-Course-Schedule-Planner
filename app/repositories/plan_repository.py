from app.repositories.base import BaseRepository


class PlanRepository(BaseRepository):
    """Persistence operations for plan records."""

    def list_semesters(self):
        return self.connection.execute(
            'SELECT * FROM Semesters ORDER BY year DESC, semester_name'
        ).fetchall()

    def list_drafts(self, student_id):
        return self.connection.execute(
            '''SELECT p.plan_id, p.created_date, s.semester_name, s.year
               FROM SemesterPlans p
               JOIN Semesters s ON s.semester_id = p.semester_id
               WHERE p.student_id = ? AND p.status = 'Draft'
               ORDER BY p.plan_id DESC''',
            (student_id,)
        ).fetchall()

    def list_sections(self, semester_id):
        return self.connection.execute(
            '''SELECT s.*, c.course_code, c.course_name, c.credit_hours
               FROM Sections s JOIN Courses c ON c.course_id = s.course_id
               WHERE s.semester_id = ?
               ORDER BY c.course_code, s.section_number''',
            (semester_id,)
        ).fetchall()

    def get_draft(self, student_id, plan_id):
        return self.connection.execute(
            "SELECT * FROM SemesterPlans WHERE plan_id = ? "
            "AND student_id = ? AND status = 'Draft'",
            (plan_id, student_id),
        ).fetchone()

    def selected_sections(self, plan_id):
        return [row['section_id'] for row in self.connection.execute(
            'SELECT section_id FROM PlanItems WHERE plan_id = ?', (plan_id,)
        )]

    def semester_exists(self, semester_id):
        return self.connection.execute(
            'SELECT 1 FROM Semesters WHERE semester_id=?',
            (semester_id,)
        ).fetchone() is not None

    def section_in_semester(self, section_id, semester_id):
        return self.connection.execute(
            'SELECT course_id FROM Sections WHERE section_id=? AND semester_id=?',
            (section_id, semester_id)
        ).fetchone()

    def create_draft(self, student_id, semester_id):
        cursor = self.connection.execute(
            'INSERT INTO SemesterPlans(student_id, semester_id) VALUES (?, ?)',
            (student_id, semester_id)
        )
        return cursor.lastrowid

    def replace_items(self, plan_id, section_ids):
        self.connection.execute(
            'DELETE FROM PlanItems WHERE plan_id=?',
            (plan_id,)
        )
        self.connection.executemany(
            'INSERT INTO PlanItems(plan_id, section_id) VALUES (?, ?)',
            [(plan_id, section_id) for section_id in section_ids]
        )

    def comparison_sections(self, student_id, plan_id):
        return self.connection.execute(
            """
            SELECT s.section_id, c.course_id, c.course_code, c.course_name,
                   c.credit_hours, s.section_number, s.day,
                   s.start_time, s.end_time
            FROM PlanItems p JOIN SemesterPlans d USING(plan_id)
            JOIN Sections s ON s.section_id=p.section_id
            JOIN Courses c ON s.course_id=c.course_id
            WHERE d.student_id=? AND d.plan_id=? AND d.status='Draft'
              AND d.semester_id=s.semester_id
            ORDER BY c.course_code, s.section_number
            """,
            (student_id, plan_id)
        ).fetchall()

    def semester(self, semester_id):
        return self.connection.execute(
            'SELECT * FROM Semesters WHERE semester_id=?',
            (semester_id,)
        ).fetchone()
