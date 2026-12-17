from app.repositories.base import BaseRepository


class UserRepository(BaseRepository):
    """Persistence operations for user records."""

    def find_user_by_email(self, email, role):
        tables = {
            'student': ('Students', 'student_id'),
            'admin': ('Administrators', 'admin_id')
        }

        # Reject invalid account types
        if role not in tables:
            return None

        table, key = tables[role]

        return self.connection.execute(
            f'SELECT {key} AS user_id, name, email, password_hash '
            f'FROM {table} WHERE email=?',
            (email,)
        ).fetchone()
