from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, abort

from app.models.user import find_user_by_email, verify_password
from app.models.enrollment import active_sections
from app.services.gpa_service import cgpa


auth_bp = Blueprint('auth', __name__)


# Check if the user is logged in and has the required role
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

        user = find_user_by_email(
            request.form.get('email', '').strip(), role
        )

        if user and verify_password(user['password_hash'], request.form.get('password', '')):
            session.clear()

            session.update(
                user_id=user['user_id'],
                name=user['name'],
                role=role
            )

            return redirect(url_for(
                'auth.student_dashboard' if role == 'student'
                else 'auth.admin_dashboard'
            ))

        flash('Invalid email or password.', 'error')

    return render_template('login.html')


# Display the student's courses and GPA
@auth_bp.get('/student/dashboard')
@role_required('student')
def student_dashboard():
    return render_template(
        'dashboard.html',
        sections=active_sections(session['user_id']),
        gpa=cgpa(session['user_id'])
    )


# Display the admin dashboard
@auth_bp.get('/admin/dashboard')
@role_required('admin')
def admin_dashboard():
    return render_template(
        'dashboard.html',
        sections=[],
        gpa=None
    )


# Log out the current user
@auth_bp.post('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))