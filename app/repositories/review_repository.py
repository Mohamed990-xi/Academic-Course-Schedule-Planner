from app.repositories.base import BaseRepository


class ReviewRepository(BaseRepository):
    """Persistence operations for review records."""

    def student_requests(self, student_id):
        return self.connection.execute(
            """
            SELECT request_id, request_type, reason, status, admin_comment
            FROM ReviewRequests
            WHERE student_id = ?
            ORDER BY request_id DESC
            """,
            (student_id,)
        ).fetchall()

    def admin_requests(self, status=None):
        sql = """
            SELECT r.*, s.name AS student_name, s.email,
                   a.name AS reviewer_name
            FROM ReviewRequests r
            JOIN Students s USING(student_id)
            LEFT JOIN Administrators a USING(admin_id)
        """
        values = []

        if status is not None:
            sql += ' WHERE r.status = ?'
            values.append(status)

        sql += " ORDER BY CASE r.status WHEN 'Pending' THEN 0 ELSE 1 END, r.request_id DESC"
        return self.connection.execute(sql, values).fetchall()

    def request_counts(self):
        counts = {'Pending': 0, 'Approved': 0, 'Rejected': 0}

        rows = self.connection.execute(
            'SELECT status, COUNT(*) AS total FROM ReviewRequests GROUP BY status'
        ).fetchall()

        for row in rows:
            counts[row['status']] = row['total']

        return counts

    def create_request(self, student_id, request_type, reason):
        cursor = self.connection.execute(
            """
            INSERT INTO ReviewRequests(student_id, request_type, reason)
            VALUES (?, ?, ?)
            """,
            (student_id, request_type, reason)
        )
        return cursor.lastrowid

    def save_decision(self, request_id, admin_id, status, comment):
        return self.connection.execute(
            """
            UPDATE ReviewRequests
            SET admin_id = ?, status = ?, admin_comment = ?
            WHERE request_id = ? AND status = 'Pending'
            """,
            (admin_id, status, comment, request_id)
        ).rowcount

    def request_owner(self, request_id):
        return self.connection.execute(
            'SELECT student_id, request_type FROM ReviewRequests WHERE request_id=?',
            (request_id,)
        ).fetchone()
