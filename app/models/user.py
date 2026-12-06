from app.db import get_db
from werkzeug.security import check_password_hash


# Find a user by email and account type
def find_user_by_email(email, role):
    tables = {
        'student': ('Students', 'student_id'),
        'admin': ('Administrators', 'admin_id')
    }

    # Reject invalid account types
    if role not in tables:
        return None

    table, key = tables[role]

    return get_db().execute(
        f'SELECT {key} AS user_id, name, email, password_hash '
        f'FROM {table} WHERE email=?',
        (email,)
    ).fetchone()


# Verify the entered password against the stored password hash
def verify_password(password_hash, password):
    return check_password_hash(password_hash, password)