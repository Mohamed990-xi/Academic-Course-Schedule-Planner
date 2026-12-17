from app.repositories.factory import repositories
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.controllers.auth_controller import role_required


from app.services.gpa_service import POINTS
from app.services.grade_service import (
    grade_management_rows,
    record_grade,
    update_graduation_requirement
)


grades_bp = Blueprint('grades', __name__, url_prefix='/admin')


def optional_id(source, name):
    value = source.get(name, '')

    if not value:
        return None

    try:
        parsed = int(value)
    except (TypeError, ValueError):
        abort(400)

    if parsed <= 0 or parsed > 9223372036854775807:
        abort(400)

    return parsed


@grades_bp.get('/grades')
@role_required('admin')
def index():
    student_id = optional_id(request.args, 'student_id')
    semester_id = optional_id(request.args, 'semester_id')

    return render_template(
        'admin/grades.html',
        records=grade_management_rows(student_id, semester_id),
        students=repositories().grade.students(),
        semesters=repositories().timetable.available_semesters(),
        selected_student=student_id,
        selected_semester=semester_id,
        grades=list(POINTS)
    )


@grades_bp.post('/grades/<int:enrollment_id>')
@role_required('admin')
def save_grade(enrollment_id):
    student_id = optional_id(request.form, 'student_id')
    semester_id = optional_id(request.form, 'semester_id')

    try:
        record_grade(enrollment_id, request.form.get('grade', ''))
        flash('Official grade saved. Academic calculations are updated.', 'success')
    except ValueError as error:
        flash(str(error), 'error')

    return redirect(url_for(
        'grades.index',
        student_id=student_id,
        semester_id=semester_id
    ))


@grades_bp.get('/graduation')
@role_required('admin')
def graduation():
    return render_template('admin/graduation.html', programs=repositories().grade.programs())


@grades_bp.post('/graduation/<int:program_id>')
@role_required('admin')
def save_graduation(program_id):
    try:
        update_graduation_requirement(program_id, request.form.get('credits'))
        flash('Graduation requirement saved.', 'success')
    except ValueError as error:
        flash(str(error), 'error')

    return redirect(url_for('grades.graduation'))
