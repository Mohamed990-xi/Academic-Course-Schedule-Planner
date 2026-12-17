"""Compatibility functions; persistence lives in repositories."""
from app.repositories.factory import repositories


def search_courses(q='', credits='', sort='code'):
    return repositories().course.search_courses(q, credits, sort)


def prerequisites(course_id):
    return repositories().course.prerequisites(course_id)
