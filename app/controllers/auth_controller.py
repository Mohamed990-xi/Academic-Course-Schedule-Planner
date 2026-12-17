from functools import wraps
from flask import (
    Blueprint, render_template, request, redirect,
    url_for, session, flash, abort
)

from app.repositories.factory import repositories
from app.models.user import verify_password

from app.services.gpa_service import cgpa, recent_semester_summary


auth_bp = Blueprint('auth', __name__)


# Restrict access based on the user's role
def role_required(role):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):

            if 'user_id' not in session:
                return redirect(url_for('auth.login'))

            if session.get('role') != role:
                abort(403)

            return fn(*args, **kwargs)

        return wrapped

    return decorator


# Handle user login
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':
        role = request.form.get('role', '')

        user = repositories().user.find_user_by_email(
            request.form.get('email', '').strip(),
            role
        )

        if user and verify_password(
            user['password_hash'],
            request.form.get('password', '')
        ):
            session.clear()

            session.update(
                user_id=user['user_id'],
                name=user['name'],
                role=role
            )

            return redirect(
                url_for(
                    'auth.student_dashboard'
                    if role == 'student'
                    else 'auth.admin_dashboard'
                )
            )

        flash('Invalid email or password.', 'error')

    return render_template('login.html')


# Display the student dashboard
@auth_bp.get('/student/dashboard')
@role_required('student')
def student_dashboard():
    return render_template(
        'dashboard.html',
        sections=repositories().enrollment.active_sections(session['user_id']),
        gpa=cgpa(session['user_id']),
        recent_semester=recent_semester_summary(session['user_id'])
    )


# Display the administrator dashboard
@auth_bp.get('/admin/dashboard')
@role_required('admin')
def admin_dashboard():
    repo = repositories().admin

    return render_template(
        'admin/dashboard.html',
        counts=repo.dashboard_counts(),
        requests=repo.recent_pending_requests()
    )


# Handle user logout
@auth_bp.post('/logout')
def logout():
    session.clear()

    return redirect(url_for('auth.login'))
