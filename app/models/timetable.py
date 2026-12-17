"""Compatibility functions; persistence lives in repositories."""
from app.repositories.factory import repositories


def available_semesters():
    return repositories().timetable.available_semesters()
