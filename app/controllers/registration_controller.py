from flask import Blueprint, session, render_template, redirect, url_for, flash

from app.controllers.auth_controller import role_required
from app.models.section import sections
from app.models.enrollment import active_sections
from app.services.registration_service import register


registration_bp = Blueprint('registration', __name__)


# Display available sections and the student's current registrations
@registration_bp.get('/registration')
@role_required('student')
def index():
    return render_template(
        'registration.html',
        sections=sections(),
        active=active_sections(session['user_id'])
    )


# Register the student in the selected section
@registration_bp.post('/registration/<int:section_id>')
@role_required('student')
def submit(section_id):
    errors = register(session['user_id'], section_id)

    # Display any registration errors
    for error in errors:
        flash(error, 'error')

    if not errors:
        flash('Registration successful.', 'success')

    return redirect(url_for('registration.index'))