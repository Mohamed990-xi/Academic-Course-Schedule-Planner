from app.repositories.base import BaseRepository


class TimetableRepository(BaseRepository):
    """Persistence operations for timetable records."""

    def available_semesters(self):
        return self.connection.execute(
            """
            SELECT semester_id, semester_name, year
            FROM Semesters
            ORDER BY year DESC,
                     CASE semester_name
                         WHEN 'Fall' THEN 3
                         WHEN 'Summer' THEN 2
                         WHEN 'Spring' THEN 1
                         ELSE 0
                     END DESC,
                     semester_id DESC
            """
        ).fetchall()
