from app.repositories.factory import repositories

from app.services.gpa_service import POINTS
from app.services.notification_service import notify_seat_open


def record_grade(enrollment_id, grade):
    """Save a grade without merging or deleting any historical attempt."""
    if not isinstance(enrollment_id, int) or not 0 < enrollment_id <= 9223372036854775807:
        raise ValueError('Enrollment not found.')

    grade = str(grade).strip().upper()

    if grade not in POINTS:
        raise ValueError('Select a valid official grade.')

    repo = repositories()

    # A completed attempt no longer occupies an active registration seat.
    with repo.unit_of_work.transaction():
        enrollment = repo.grade.enrollment_for_grading(enrollment_id)

        if enrollment is None:
            raise ValueError('Enrollment not found.')

        if enrollment['status'] == 'Dropped':
            raise ValueError('A dropped enrollment cannot receive an official grade.')

        before = None
        if enrollment['status'] == 'Active':
            before = repo.enrollment.section_for_registration(enrollment['section_id'])
            released = repo.enrollment.release_seat(enrollment['section_id'])

            if released != 1:
                raise ValueError('The active seat count is inconsistent. Grade not saved.')

        if repo.grade.mark_completed(enrollment_id, grade) != 1:
            raise ValueError('Unable to update the official grade.')

        notify_seat_open(repo, before)


def grade_management_rows(student_id=None, semester_id=None):
    """Annotate attempts so an administrator can identify repeats and latest grades."""
    records = repositories().grade.grade_records(student_id)
    completed_by_course = {}

    for record in records:
        if record['status'] != 'Completed' or record['grade'] not in POINTS:
            continue

        key = (record['student_id'], record['course_id'])
        completed_by_course.setdefault(key, []).append(record['enrollment_id'])

    rows = []

    for record in reversed(records):
        if semester_id is not None and record['semester_id'] != semester_id:
            continue

        key = (record['student_id'], record['course_id'])
        attempts = completed_by_course.get(key, [])
        row = dict(record)
        row['official_attempts'] = len(attempts)
        row['latest_for_cgpa'] = bool(attempts and attempts[-1] == record['enrollment_id'])
        rows.append(row)

    return rows


def update_graduation_requirement(program_id, credits):
    if not isinstance(program_id, int) or not 0 < program_id <= 9223372036854775807:
        raise ValueError('Academic program not found.')

    try:
        value = int(str(credits))
    except (TypeError, ValueError):
        raise ValueError('Enter a positive whole number of credits.') from None

    if value <= 0 or value > 9223372036854775807:
        raise ValueError('Enter a valid positive graduation credit requirement.')

    repo = repositories()
    with repo.unit_of_work.transaction():
        if repo.grade.save_graduation_credits(program_id, value) != 1:
            raise ValueError('Academic program not found.')
