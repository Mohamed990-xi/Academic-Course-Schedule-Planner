import sqlite3
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, abort
)

from app.controllers.auth_controller import role_required
from app.db import get_db
from app.models.admin import rows, SPECS
from app.services.admin_service import change, delete, prerequisite


admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


# Manage academic records
@admin_bp.route('/manage/<kind>', methods=['GET', 'POST'])
@role_required('admin')
def manage(kind):

    if kind not in SPECS:
        abort(404)

    # Handle adding, updating, and deleting records
    if request.method == 'POST':
        try:
            ident = int(request.form['id']) if request.form.get('id') else None

            if request.form.get('action') == 'delete':
                delete(kind, ident)
            else:
                change(kind, request.form, ident)

            flash('Changes saved.', 'success')

        except (ValueError, KeyError, sqlite3.IntegrityError) as exc:
            flash(
                'Invalid or conflicting data. ' + str(exc)
                if isinstance(exc, ValueError)
                else 'Change rejected: duplicate, invalid or referenced record.',
                'error'
            )

        return redirect(url_for('admin.manage', kind=kind))

    # Retrieve records for the management page
    db = get_db()
    table, key, fields = SPECS[kind]
    records = rows(kind)

    # Find the selected record when editing
    selected = next(
        (r for r in records if str(r[key]) == request.args.get('edit')),
        None
    )

    return render_template(
        'admin/manage.html',
        kind=kind,
        records=records,
        key=key,
        fields=fields,
        selected=selected,
        courses=rows('courses'),
        semesters=db.execute(
            'SELECT * FROM Semesters ORDER BY year DESC'
        ).fetchall()
    )


# Manage course prerequisites
@admin_bp.route('/prerequisites', methods=['GET', 'POST'])
@role_required('admin')
def prerequisites():

    if request.method == 'POST':
        try:
            prerequisite(
                request.form['course_id'],
                request.form['prerequisite_course_id'],
                request.form.get('action') == 'delete'
            )

            flash('Changes saved.', 'success')

        except (ValueError, KeyError, sqlite3.IntegrityError):
            flash(
                'Invalid, duplicate or circular prerequisite.',
                'error'
            )

        return redirect(url_for('admin.prerequisites'))

    # Retrieve existing prerequisite relationships
    records = get_db().execute(
        'SELECT p.*, c.course_code AS course, r.course_code AS required '
        'FROM CoursePrerequisites p '
        'JOIN Courses c ON c.course_id=p.course_id '
        'JOIN Courses r ON r.course_id=p.prerequisite_course_id'
    ).fetchall()

    return render_template(
        'admin/prerequisites.html',
        records=records,
        courses=rows('courses')
    )