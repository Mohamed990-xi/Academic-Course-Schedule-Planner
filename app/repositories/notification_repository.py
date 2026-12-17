from app.repositories.base import BaseRepository


class NotificationRepository(BaseRepository):
    """All inbox access is scoped to a student."""

    def create(self, student_id, category, message):
        return self.connection.execute(
            'INSERT INTO Notifications(student_id, category, message) VALUES (?,?,?)',
            (student_id, category, message)
        ).lastrowid

    def list_for_student(self, student_id):
        return self.connection.execute(
            """
            SELECT notification_id, category, message, is_read, created_at
            FROM Notifications WHERE student_id=?
            ORDER BY notification_id DESC
            """,
            (student_id,)
        ).fetchall()

    def unread_count(self, student_id):
        return self.connection.execute(
            'SELECT COUNT(*) FROM Notifications WHERE student_id=? AND is_read=0',
            (student_id,)
        ).fetchone()[0]

    def mark_read(self, student_id, notification_id):
        return self.connection.execute(
            'UPDATE Notifications SET is_read=1 WHERE student_id=? AND notification_id=?',
            (student_id, notification_id)
        ).rowcount

    def mark_all_read(self, student_id):
        return self.connection.execute(
            'UPDATE Notifications SET is_read=1 WHERE student_id=? AND is_read=0',
            (student_id,)
        ).rowcount
