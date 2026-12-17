"""Non-reserving waitlist operations."""
from datetime import datetime

from app.repositories.factory import repositories


def period_is_open(period, now=None):
    if period is None:
        return False

    now = now if now is not None else datetime.now()

    return (
        datetime.fromisoformat(period['start_datetime'])
        <= now
        <= datetime.fromisoformat(period['end_datetime'])
    )


def join_waitlist(student_id, section_id):
    repo = repositories()

    with repo.unit_of_work.transaction():
        section = repo.enrollment.section_for_registration(section_id)

        if section is None:
            raise ValueError('Section not found.')

        period = repo.enrollment.registration_period(section['semester_id'])

        if not period_is_open(period):
            raise ValueError('Add/Drop period is closed.')

        if section['enrolled_count'] < section['capacity']:
            raise ValueError('Seats are available. Use course registration.')

        if repo.waitlist.has_course_attempt(
            student_id, section['course_id'], section['semester_id']
        ):
            raise ValueError('You already registered or completed this course in this semester.')

        if repo.waitlist.add(student_id, section_id) != 1:
            raise ValueError('You are already on this waitlist.')


def cancel_waitlist(student_id, section_id):
    repo = repositories()

    with repo.unit_of_work.transaction():
        if repo.waitlist.cancel(student_id, section_id) != 1:
            raise ValueError('Waitlist entry not found.')
