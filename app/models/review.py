"""Compatibility functions; persistence lives in repositories."""
from app.repositories.factory import repositories


def student_requests(student_id):
    return repositories().review.student_requests(student_id)


def admin_requests(status=None):
    return repositories().review.admin_requests(status)


def request_counts():
    return repositories().review.request_counts()


def create_request(student_id, request_type, reason):
    return repositories().review.create_request(student_id, request_type, reason)


def save_decision(request_id, admin_id, status, comment):
    return repositories().review.save_decision(request_id, admin_id, status, comment)
