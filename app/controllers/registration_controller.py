from app.repositories.factory import repositories
from flask import Blueprint, session, render_template, redirect, url_for, flash
from app.controllers.auth_controller import role_required
from app.controllers.evolution_input import valid_id
from app.services.waitlist_service import join_waitlist, cancel_waitlist


from app.services.registration_service import register, drop_enrollment


registration_bp = Blueprint('registration', __name__)


# Display available sections and registered courses
@registration_bp.get('/registration')
@role_required('student')
def index():
    return render_template(
        'registration.html',
        sections=repositories().section.sections(),
        waiting_ids=repositories().waitlist.section_ids_for_student(session['user_id']),
        active=repositories().enrollment.active_sections(session['user_id'])
    )


# Handle course registration
@registration_bp.post('/registration/<int:section_id>')
@role_required('student')
def submit(section_id):

    errors = register(session['user_id'], section_id)

    # Display registration errors
    for error in errors:
        flash(error, 'error')

    # Confirm successful registration
    if not errors:
        flash('Registration successful.', 'success')

    return redirect(url_for('registration.index'))


@registration_bp.post('/registration/drop/<int:enrollment_id>')
@role_required('student')
def drop(enrollment_id):
    errors = drop_enrollment(session['user_id'], enrollment_id)

    for error in errors:
        flash(error, 'error')

    if not errors:
        flash('Course dropped successfully.', 'success')

    return redirect(url_for('registration.index'))



@registration_bp.get('/student/waitlist')
@role_required('student')
def waitlist():
    entries = repositories().waitlist.entries_for_student(session['user_id'])
    return render_template('evolution/waitlist.html', entries=entries)


@registration_bp.post('/student/waitlist/<int:section_id>/join')
@role_required('student')
def waitlist_join(section_id):
    try:
        join_waitlist(session['user_id'], valid_id(section_id))
        flash('You joined the waitlist. No seat has been reserved.', 'success')
    except ValueError as error:
        flash(str(error), 'error')

    return redirect(url_for('registration.waitlist'))


@registration_bp.post('/student/waitlist/<int:section_id>/cancel')
@role_required('student')
def waitlist_cancel(section_id):
    try:
        cancel_waitlist(session['user_id'], valid_id(section_id))
        flash('Waitlist entry removed.', 'success')
    except ValueError as error:
        flash(str(error), 'error')

    return redirect(url_for('registration.waitlist'))
