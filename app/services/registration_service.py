from datetime import datetime

from app.repositories.factory import repositories
from app.services.validation_service import validate
from app.services.notification_service import notify_seat_open


class RegistrationRejected(Exception):
    """A business-rule rejection that must roll back the unit of work."""

    def __init__(self, errors):
        super().__init__('; '.join(errors))
        self.errors = errors


def register(student_id, section_id):
    repo = repositories()

    try:
        with repo.unit_of_work.transaction():
            section = repo.enrollment.section_for_registration(section_id)
            errors = validate(student_id, section) if section else ['Section not found.']

            if errors:
                raise RegistrationRejected(errors)

            if repo.enrollment.reserve_seat(section_id) != 1:
                raise RegistrationRejected(['Section is full.'])

            repo.enrollment.create_enrollment(student_id, section_id)
            repo.waitlist.clear_registered_course(student_id, section_id)

    except RegistrationRejected as error:
        return error.errors

    return []


def drop_enrollment(student_id, enrollment_id):
    repo = repositories()

    try:
        with repo.unit_of_work.transaction():
            enrollment = repo.enrollment.active_enrollment(student_id, enrollment_id)

            if enrollment is None:
                raise RegistrationRejected(['Active enrollment not found.'])

            period = repo.enrollment.registration_period(enrollment['semester_id'])
            now = datetime.now()

            if not period or not (
                datetime.fromisoformat(period['start_datetime'])
                <= now
                <= datetime.fromisoformat(period['end_datetime'])
            ):
                raise RegistrationRejected(['Add/Drop period is closed.'])

            if repo.enrollment.mark_dropped(student_id, enrollment_id) != 1:
                raise RegistrationRejected(['Unable to drop enrollment.'])

            before = repo.enrollment.section_for_registration(enrollment['section_id'])

            if repo.enrollment.release_seat(enrollment['section_id']) != 1:
                raise RegistrationRejected(['Unable to release the section seat.'])

            notify_seat_open(repo, before)

    except RegistrationRejected as error:
        return error.errors

    return []
