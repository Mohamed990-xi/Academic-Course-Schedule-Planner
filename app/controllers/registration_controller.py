from flask import Blueprint, flash, redirect, render_template, session, url_for

from app.controllers.auth_controller import role_required
from app.models.enrollment import active_sections
from app.models.section import sections
from app.services.registration_service import register


registration_bp = Blueprint('registration', __name__)


# Show the available sections and the student's registered sections
@registration_bp.get('/registration')
@role_required('student')
def index():
    return render_template(
        'registration.html',
        sections=sections(),
        active=active_sections(session['user_id'])
    )


# Register the logged-in student in the chosen section
@registration_bp.post('/registration/<int:section_id>')
@role_required('student')
def submit(section_id):
    errors = register(session['user_id'], section_id)

    if errors:
        for error in errors:
            flash(error, 'error')
    else:
        flash('Registration successful.', 'success')

    return redirect(url_for('registration.index'))
