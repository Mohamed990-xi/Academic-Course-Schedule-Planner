from app.repositories.base import BaseRepository


class ForecastRepository(BaseRepository):
    """Persistence operations for forecast records."""

    def __init__(self, connection_provider, plan_repository):
        super().__init__(connection_provider)
        self._plan_repository = plan_repository

    def forecast_draft(self, student_id, plan_id):
        """Return only a draft owned by the authenticated student."""
        draft = self._plan_repository.get_draft(student_id, plan_id)

        if draft is None:
            return None

        semester = self.connection.execute(
            """
            SELECT semester_id, semester_name, year
            FROM Semesters
            WHERE semester_id = ?
            """,
            (draft['semester_id'],)
        ).fetchone()

        courses = self.connection.execute(
            """
            SELECT c.course_id, c.course_code, c.course_name,
                   c.credit_hours, s.section_number
            FROM PlanItems p
            JOIN SemesterPlans d USING(plan_id)
            JOIN Sections s ON s.section_id = p.section_id
            JOIN Courses c ON c.course_id = s.course_id
            WHERE p.plan_id = ?
              AND d.student_id = ?
              AND d.status = 'Draft'
              AND s.semester_id = d.semester_id
            ORDER BY c.course_code, c.course_id
            """,
            (plan_id, student_id)
        ).fetchall()

        return {'plan_id': plan_id, 'semester': semester, 'courses': courses}
