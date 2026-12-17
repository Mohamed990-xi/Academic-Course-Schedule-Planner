"""Compatibility functions; persistence lives in repositories."""
from app.repositories.factory import repositories
from werkzeug.security import check_password_hash


def find_user_by_email(email, role):
    return repositories().user.find_user_by_email(email, role)


def verify_password(password_hash, password):
    return check_password_hash(password_hash, password)
