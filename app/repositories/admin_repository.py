from app.repositories.base import BaseRepository


SPECS = {
    'courses': (
        'Courses',
        'course_id',
        ('course_code', 'course_name', 'credit_hours')
    ),

    'sections': (
        'Sections',
        'section_id',
        (
            'course_id',
            'semester_id',
            'section_number',
            'capacity',
            'day',
            'start_time',
            'end_time'
        )
    ),

    'periods': (
        'AddDropPeriods',
        'period_id',
        ('semester_id', 'start_datetime', 'end_datetime')
    ),
}


class AdminRepository(BaseRepository):
    """Persistence operations for admin records."""

    def rows(self, kind):
        table, key, fields = SPECS[kind]

        return self.connection.execute(
            f'SELECT * FROM {table} ORDER BY {key}'
        ).fetchall()

    def save(self, kind, values, ident=None):
        table, key, fields = SPECS[kind]
        db = self.connection

        if ident is None:
            db.execute(
                f'INSERT INTO {table} ({",".join(fields)}) '
                f'VALUES ({",".join("?" for _ in fields)})',
                values
            )

        else:
            result = db.execute(
                f'UPDATE {table} SET '
                + ','.join(f'{f}=?' for f in fields)
                + f' WHERE {key}=?',
                (*values, ident)
            )

            if not result.rowcount:
                raise ValueError('Record not found.')

    def remove(self, kind, ident):
        table, key, _ = SPECS[kind]

        self.connection.execute(
            f'DELETE FROM {table} WHERE {key}=?',
            (ident,)
        )

    def semesters(self):
        return self.connection.execute(
            'SELECT * FROM Semesters ORDER BY year DESC'
        ).fetchall()

    def prerequisite_rows(self):
        return self.connection.execute(
            'SELECT p.*, c.course_code AS course, r.course_code AS required '
            'FROM CoursePrerequisites p '
            'JOIN Courses c ON c.course_id=p.course_id '
            'JOIN Courses r ON r.course_id=p.prerequisite_course_id'
        ).fetchall()

    def section_by_id(self, section_id):
        return self.connection.execute(
            'SELECT * FROM Sections WHERE section_id=?', (section_id,)
        ).fetchone()

    def active_enrollment_count(self, section_id):
        return self.connection.execute(
            "SELECT COUNT(*) FROM Enrollments WHERE section_id=? AND status='Active'",
            (section_id,)
        ).fetchone()[0]

    def section_has_history(self, section_id):
        return self.connection.execute(
            'SELECT 1 FROM Enrollments WHERE section_id=? LIMIT 1',
            (section_id,)
        ).fetchone() is not None

    def remove_prerequisite(self, course, required):
        self.connection.execute(
            'DELETE FROM CoursePrerequisites WHERE course_id=? AND prerequisite_course_id=?',
            (course, required)
        )

    def would_create_cycle(self, course, required):
        return self.connection.execute(
            'WITH RECURSIVE chain(id) AS ('
            'SELECT ? UNION '
            'SELECT p.prerequisite_course_id FROM CoursePrerequisites p '
            'JOIN chain c ON p.course_id=c.id'
            ') SELECT 1 FROM chain WHERE id=?',
            (required, course)
        ).fetchone() is not None

    def add_prerequisite(self, course, required):
        self.connection.execute(
            'INSERT INTO CoursePrerequisites VALUES (?,?)',
            (course, required)
        )

    def dashboard_counts(self):
        queries = {
            'Courses': 'SELECT COUNT(*) FROM Courses',
            'Sections': 'SELECT COUNT(*) FROM Sections',
            'Students': 'SELECT COUNT(*) FROM Students',
            'Pending requests': "SELECT COUNT(*) FROM ReviewRequests WHERE status='Pending'"
        }
        return {
            label: self.connection.execute(query).fetchone()[0]
            for label, query in queries.items()
        }

    def recent_pending_requests(self):
        return self.connection.execute(
            "SELECT r.request_type, s.name FROM ReviewRequests r "
            "JOIN Students s ON s.student_id=r.student_id "
            "WHERE r.status='Pending' ORDER BY r.request_id DESC LIMIT 5"
        ).fetchall()
