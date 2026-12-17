from flask import Blueprint, abort, request, session, render_template, send_file
from app.controllers.auth_controller import role_required
from app.services.timetable_service import weekly_timetable, timetable_pdf


timetable_bp = Blueprint('timetable', __name__)


def selected_timetable():
    semester_id = request.args.get('semester_id', type=int)

    if request.args.get('semester_id') and semester_id is None:
        abort(400)

    try:
        return weekly_timetable(session['user_id'], semester_id)
    except ValueError:
        abort(404)


@timetable_bp.get('/student/timetable')
@role_required('student')
def index():
    return render_template(
        'academic/timetable.html',
        timetable=selected_timetable()
    )


@timetable_bp.get('/student/timetable.pdf')
@role_required('student')
def download():
    timetable = selected_timetable()
    pdf = timetable_pdf(timetable)

    response = send_file(
        pdf,
        mimetype='application/pdf',
        as_attachment=True,
        download_name='weekly_timetable.pdf'
    )
    response.headers['Cache-Control'] = 'private, no-store'
    return response
