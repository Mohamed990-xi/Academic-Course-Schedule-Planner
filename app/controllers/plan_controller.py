from app.repositories.factory import repositories
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from app.controllers.auth_controller import role_required
from app.controllers.evolution_input import optional_id
from app.services.comparison_service import compare_plans

from app.services.plan_service import save_draft


plan_bp = Blueprint('plan', __name__, url_prefix='/student/planner')


@plan_bp.route('/', methods=['GET', 'POST'])
@role_required('student')
def index():
    student_id = session['user_id']
    semesters = repositories().plan.list_semesters()
    default_id = semesters[0]['semester_id'] if semesters else None
    plan_id = request.values.get('plan_id', type=int)
    draft = repositories().plan.get_draft(student_id, plan_id) if plan_id is not None else None
    if plan_id is not None and draft is None:
        abort(404)

    semester_id = draft['semester_id'] if draft else request.values.get(
        'semester_id', default_id, type=int
    )
    selected = repositories().plan.selected_sections(plan_id) if draft else []
    if request.method == 'POST':
        raw_sections = request.form.getlist('section_ids')
        try:
            saved_id = save_draft(student_id, semester_id, raw_sections, plan_id)
        except ValueError as error:
            flash(str(error), 'error')
            selected = [int(value) for value in raw_sections if value.isdigit()]
        else:
            flash('Draft saved successfully. No seats were reserved.', 'success')
            return redirect(url_for('plan.index', plan_id=saved_id))

    return render_template(
        'planner/index.html', semesters=semesters, semester_id=semester_id,
        sections=repositories().plan.list_sections(semester_id) if semester_id else [],
        drafts=repositories().plan.list_drafts(student_id), selected=selected, plan_id=plan_id,
    )



@plan_bp.get('/compare')
@role_required('student')
def compare():
    student_id = session['user_id']
    drafts = repositories().plan.list_drafts(student_id)
    first_id = optional_id(request.args, 'first')
    second_id = optional_id(request.args, 'second')
    result = None

    if first_id is not None and second_id is not None:
        try:
            result = compare_plans(student_id, first_id, second_id)
        except LookupError:
            abort(404)
        except ValueError as error:
            flash(str(error), 'error')

    return render_template(
        'evolution/compare.html', drafts=drafts,
        first_id=first_id, second_id=second_id, result=result
    )
