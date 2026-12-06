from app.db import get_db
from werkzeug.security import check_password_hash


def find_user_by_email(email, role):

    # Define the table and ID column for each role
    tables = {
        'student': ('Students', 'student_id'),
        'admin': ('Administrators', 'admin_id')
    }

    # Check if the role is valid
    if role not in tables:
        return None

    table, key = tables[role]

    # Find the user by email in the appropriate table
    return get_db().execute(
        f'SELECT {key} AS user_id, name, email, password_hash '
        f'FROM {table} WHERE email=?',
        (email,)
    ).fetchone()


def verify_password(password_hash, password):

    # Check if the entered password matches the stored hash
    return check_password_hash(password_hash, password)