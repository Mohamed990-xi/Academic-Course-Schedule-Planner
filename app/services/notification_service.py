"""Notification changes share the transaction of the academic event."""
from app.repositories.factory import repositories
from app.services.waitlist_service import period_is_open


def notify_seat_open(repo, before):
    """Called inside the existing write transaction; never commits independently."""
    if before is None or before['enrolled_count'] < before['capacity']:
        return

    current = repo.enrollment.section_for_registration(before['section_id'])

    if current is None or current['enrolled_count'] >= current['capacity']:
        return

    period = repo.enrollment.registration_period(current['semester_id'])

    if not period_is_open(period):
        return

    label = repo.waitlist.section_label(before['section_id'])
    waiting = repo.waitlist.students_for_section(before['section_id'])

    if not waiting or label is None:
        return

    message = (
        f"A seat is available for {label['course_code']} "
        f"section {label['section_number']}. "
        "Registration is not guaranteed; normal rules still apply."
    )

    for student in waiting:
        repo.notification.create(student['student_id'], 'Seat available', message)


def notify_review_decision(repo, request_id, decision):
    owner = repo.review.request_owner(request_id)

    if owner is not None:
        message = f"Request #{request_id} ({owner['request_type']}): {decision}."
        repo.notification.create(owner['student_id'], 'Review decision', message)


def read_notification(student_id, notification_id):
    repo = repositories()

    with repo.unit_of_work.transaction():
        if repo.notification.mark_read(student_id, notification_id) != 1:
            raise LookupError('Notification not found.')


def read_all_notifications(student_id):
    repo = repositories()

    with repo.unit_of_work.transaction():
        return repo.notification.mark_all_read(student_id)
