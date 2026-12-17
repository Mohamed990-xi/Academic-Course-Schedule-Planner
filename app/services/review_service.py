from app.repositories.factory import repositories
from app.services.notification_service import notify_review_decision


REQUEST_TYPES = (
    'Grade review',
    'Registration review',
    'Graduation review',
    'Other academic issue'
)

DECISIONS = ('Approved', 'Rejected')


def submit_request(student_id, request_type, reason):
    request_type = request_type.strip() if isinstance(request_type, str) else ''
    reason = reason.strip() if isinstance(reason, str) else ''

    if request_type not in REQUEST_TYPES:
        raise ValueError('Select a valid request type.')

    if not reason or len(reason) > 1000:
        raise ValueError('Enter a reason of 1 to 1000 characters.')

    repo = repositories()
    with repo.unit_of_work.transaction():
        return repo.review.create_request(student_id, request_type, reason)


def decide_request(request_id, admin_id, decision, comment):
    if not isinstance(request_id, int) or not 0 < request_id <= 9223372036854775807:
        raise ValueError('Request not found.')

    decision = decision.strip() if isinstance(decision, str) else ''
    comment = comment.strip() if isinstance(comment, str) else ''

    if decision not in DECISIONS:
        raise ValueError('Choose Approve or Reject.')

    if not comment or len(comment) > 1000:
        raise ValueError('Enter a decision comment of 1 to 1000 characters.')

    repo = repositories()

    # Only the first valid decision succeeds; no academic records are touched.
    with repo.unit_of_work.transaction():
        changed = repo.review.save_decision(request_id, admin_id, decision, comment)

        if changed != 1:
            raise ValueError('Request was not found or has already been reviewed.')

        notify_review_decision(repo, request_id, decision)
