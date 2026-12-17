"""Compatibility functions; persistence lives in repositories."""
from app.repositories.factory import repositories


def sections(course_id=None):
    return repositories().section.sections(course_id)
