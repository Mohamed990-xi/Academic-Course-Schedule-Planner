"""Compatibility functions; persistence lives in repositories."""
from app.repositories.factory import repositories


def active_sections(student_id):
    return repositories().enrollment.active_sections(student_id)
