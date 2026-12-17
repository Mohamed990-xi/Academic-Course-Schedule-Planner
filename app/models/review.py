from app.db import get_db


def student_requests(student_id):
    return get_db().execute(
        """
        SELECT request_id, request_type, reason, status, admin_comment
        FROM ReviewRequests
        WHERE student_id = ?
        ORDER BY request_id DESC
        """,
        (student_id,)
    ).fetchall()


def admin_requests(status=None):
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
    return get_db().execute(sql, values).fetchall()


def request_counts():
    counts = {'Pending': 0, 'Approved': 0, 'Rejected': 0}

    rows = get_db().execute(
        'SELECT status, COUNT(*) AS total FROM ReviewRequests GROUP BY status'
    ).fetchall()

    for row in rows:
        counts[row['status']] = row['total']

    return counts


def create_request(student_id, request_type, reason):
    cursor = get_db().execute(
        """
        INSERT INTO ReviewRequests(student_id, request_type, reason)
        VALUES (?, ?, ?)
        """,
        (student_id, request_type, reason)
    )
    return cursor.lastrowid


def save_decision(request_id, admin_id, status, comment):
    return get_db().execute(
        """
        UPDATE ReviewRequests
        SET admin_id = ?, status = ?, admin_comment = ?
        WHERE request_id = ? AND status = 'Pending'
        """,
        (admin_id, status, comment, request_id)
    ).rowcount
