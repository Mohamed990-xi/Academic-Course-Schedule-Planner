from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from app.controllers.auth_controller import role_required
from app.models.review import admin_requests, request_counts, student_requests
from app.services.review_service import REQUEST_TYPES, decide_request, submit_request


reviews_bp = Blueprint('reviews', __name__)


@reviews_bp.route('/student/requests', methods=['GET', 'POST'])
@role_required('student')
def student_index():
    student_id = session['user_id']

    if request.method == 'POST':
        try:
            submit_request(
                student_id,
                request.form.get('request_type', ''),
                request.form.get('reason', '')
            )
            flash('Your academic review request has been submitted.', 'success')
        except ValueError as error:
            flash(str(error), 'error')

        return redirect(url_for('reviews.student_index'))

    return render_template(
        'academic/requests.html',
        requests=student_requests(student_id),
        request_types=REQUEST_TYPES
    )


@reviews_bp.get('/admin/requests')
@role_required('admin')
def admin_index():
    status = request.args.get('status', 'Pending')

    if status not in ('Pending', 'Approved', 'Rejected', 'All'):
        abort(400)

    return render_template(
        'admin/requests.html',
        requests=admin_requests(None if status == 'All' else status),
        counts=request_counts(),
        selected_status=status
    )


@reviews_bp.post('/admin/requests/<int:request_id>/decision')
@role_required('admin')
def decision(request_id):
    try:
        decide_request(
            request_id,
            session['user_id'],
            request.form.get('decision', ''),
            request.form.get('comment', '')
        )
        flash('Request decision saved.', 'success')
    except ValueError as error:
        flash(str(error), 'error')

    return redirect(url_for('reviews.admin_index', status='All'))
