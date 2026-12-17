from flask import abort, redirect, url_for, flash
from app.repositories.factory import repositories
from app.controllers.evolution_input import valid_id
from app.services.notification_service import read_notification, read_all_notifications
from flask import Blueprint, session, render_template
from app.controllers.auth_controller import role_required
from app.services.academic_service import graduation_progress, recommended_courses


academic_bp = Blueprint('academic', __name__)


@academic_bp.get('/student/progress')
@role_required('student')
def progress():
    result = graduation_progress(session['user_id'])
    return render_template('academic/progress.html', progress=result)


@academic_bp.get('/student/recommendations')
@role_required('student')
def recommendations():
    courses = recommended_courses(session['user_id'])
    return render_template('academic/recommendations.html', recommendations=courses)



@academic_bp.get('/student/notifications')
@role_required('student')
def notifications():
    student_id = session['user_id']
    repo = repositories().notification

    return render_template(
        'evolution/notifications.html',
        items=repo.list_for_student(student_id),
        unread_count=repo.unread_count(student_id)
    )


@academic_bp.post('/student/notifications/<int:notification_id>/read')
@role_required('student')
def notification_read(notification_id):
    try:
        read_notification(session['user_id'], valid_id(notification_id))
    except LookupError:
        abort(404)

    return redirect(url_for('academic.notifications'))


@academic_bp.post('/student/notifications/read-all')
@role_required('student')
def notifications_read_all():
    read_all_notifications(session['user_id'])
    flash('All notifications marked as read.', 'success')
    return redirect(url_for('academic.notifications'))
