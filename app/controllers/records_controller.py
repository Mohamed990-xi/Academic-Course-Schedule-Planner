from app.repositories.factory import repositories
from flask import Blueprint, abort, flash, render_template, request, send_file, session

from app.controllers.auth_controller import role_required

from app.services.forecast_service import compare_scenarios, prediction_context
from app.services.gpa_service import POINTS
from app.services.transcript_service import transcript
from app.services.transcript_pdf import transcript_pdf


records_bp = Blueprint('records', __name__, url_prefix='/student')


def optional_positive_id(source, key):
    value = source.get(key, '')

    if value == '':
        return None

    try:
        parsed = int(value)
    except (TypeError, ValueError):
        abort(400)

    if not 0 < parsed <= 9223372036854775807:
        abort(400)

    return parsed


def read_scenario(form, prefix, courses):
    expected = {
        f"{prefix}_{course['course_id']}": course['course_id']
        for course in courses
    }

    submitted = {key for key in form if key.startswith(prefix + '_')}

    if submitted != set(expected):
        raise ValueError('The draft was changed or a grade selection is missing.')

    result = {}

    for key, course_id in expected.items():
        values = form.getlist(key)

        if len(values) != 1:
            raise ValueError('Enter one grade per course and scenario.')

        result[course_id] = values[0]

    return result


@records_bp.route('/gpa-prediction', methods=['GET', 'POST'])
@role_required('student')
def prediction():
    student_id = session['user_id']
    drafts = repositories().plan.list_drafts(student_id)
    source = request.form if request.method == 'POST' else request.args
    plan_id = optional_positive_id(source, 'plan_id')

    if request.method == 'POST' and plan_id is None:
        abort(400)

    if plan_id is None and drafts:
        plan_id = drafts[0]['plan_id']

    context = None
    results = None
    scenario_a = {}
    scenario_b = {}

    if plan_id is not None:
        try:
            context = prediction_context(student_id, plan_id)
        except LookupError:
            abort(404)

        if request.method == 'POST':
            try:
                scenario_a = read_scenario(request.form, 'a', context['courses'])
                scenario_b = read_scenario(request.form, 'b', context['courses'])
                results = compare_scenarios(context, scenario_a, scenario_b)
            except ValueError as error:
                flash(str(error), 'error')

    return render_template(
        'academic/prediction.html',
        drafts=drafts,
        plan_id=plan_id,
        forecast=context,
        results=results,
        grades=list(POINTS),
        scenario_a=scenario_a,
        scenario_b=scenario_b
    )


def selected_transcript():
    semester_id = optional_positive_id(request.args, 'semester_id')

    try:
        return transcript(session['user_id'], semester_id)
    except LookupError:
        abort(404)


@records_bp.get('/transcript')
@role_required('student')
def index():
    return render_template('academic/transcript.html', transcript=selected_transcript())


@records_bp.get('/transcript.pdf')
@role_required('student')
def download():
    output = transcript_pdf(selected_transcript())
    response = send_file(
        output,
        mimetype='application/pdf',
        as_attachment=True,
        download_name='academic_transcript.pdf'
    )
    response.headers['Cache-Control'] = 'private, no-store'
    return response
