from app.repositories.errors import StorageConflict
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, abort
)

from app.controllers.auth_controller import role_required
from app.repositories.factory import repositories
from app.repositories.admin_repository import SPECS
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

        except (ValueError, KeyError, StorageConflict) as exc:
            flash(
                'Invalid or conflicting data. ' + str(exc)
                if isinstance(exc, ValueError)
                else 'Change rejected: duplicate, invalid or referenced record.',
                'error'
            )

        return redirect(url_for('admin.manage', kind=kind))

    # Retrieve records for the management page
    table, key, fields = SPECS[kind]
    records = repositories().admin.rows(kind)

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
        courses=repositories().admin.rows('courses'),
        semesters=repositories().admin.semesters()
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

        except (ValueError, KeyError, StorageConflict):
            flash(
                'Invalid, duplicate or circular prerequisite.',
                'error'
            )

        return redirect(url_for('admin.prerequisites'))

    # Retrieve existing prerequisite relationships
    records = repositories().admin.prerequisite_rows()

    return render_template(
        'admin/prerequisites.html',
        records=records,
        courses=repositories().admin.rows('courses')
    )