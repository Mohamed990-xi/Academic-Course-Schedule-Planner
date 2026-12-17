from app.repositories.base import BaseRepository


class AcademicRepository(BaseRepository):
    """Persistence operations for academic records."""

    def student_program(self, student_id):
        """Read the student's program and its graduation requirement."""
        return self.connection.execute(
            """
            SELECT p.program_name, p.required_graduation_credits
            FROM Students s
            JOIN AcademicPrograms p USING(program_id)
            WHERE s.student_id = ?
            """,
            (student_id,)
        ).fetchone()

    def completed_attempts(self, student_id):
        return self.connection.execute(
            """
            SELECT c.course_id, c.course_code, c.course_name,
                   c.credit_hours, e.grade
            FROM Enrollments e
            JOIN Sections s USING(section_id)
            JOIN Courses c USING(course_id)
            WHERE e.student_id = ?
              AND e.status = 'Completed'
              AND e.grade IS NOT NULL
            ORDER BY c.course_code, e.enrollment_id
            """,
            (student_id,)
        ).fetchall()

    def course_requirements(self):
        """Read all catalog courses and prerequisites in two queries."""
        db = self.connection

        courses = db.execute(
            "SELECT * FROM Courses ORDER BY course_code"
        ).fetchall()

        relationships = db.execute(
            """
            SELECT p.course_id, c.course_id AS prerequisite_id,
                   c.course_code
            FROM CoursePrerequisites p
            JOIN Courses c ON c.course_id = p.prerequisite_course_id
            ORDER BY c.course_code
            """
        ).fetchall()

        requirements = {course['course_id']: [] for course in courses}

        for relation in relationships:
            requirements[relation['course_id']].append(relation)

        return courses, requirements
