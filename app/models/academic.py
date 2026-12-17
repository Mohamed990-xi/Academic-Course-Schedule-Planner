"""Compatibility functions; persistence lives in repositories."""
from app.repositories.factory import repositories


def student_program(student_id):
    return repositories().academic.student_program(student_id)


def completed_attempts(student_id):
    return repositories().academic.completed_attempts(student_id)


def course_requirements():
    return repositories().academic.course_requirements()
