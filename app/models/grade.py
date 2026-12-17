"""Compatibility functions; persistence lives in repositories."""
from app.repositories.factory import repositories


def official_attempts(student_id):
    return repositories().grade.official_attempts(student_id)


def grade_records(student_id=None):
    return repositories().grade.grade_records(student_id)


def enrollment_for_grading(enrollment_id):
    return repositories().grade.enrollment_for_grading(enrollment_id)


def mark_completed(enrollment_id, grade):
    return repositories().grade.mark_completed(enrollment_id, grade)


def students():
    return repositories().grade.students()


def programs():
    return repositories().grade.programs()


def save_graduation_credits(program_id, credits):
    return repositories().grade.save_graduation_credits(program_id, credits)


def transcript_identity(student_id):
    return repositories().grade.transcript_identity(student_id)
