from flask import Blueprint, request, render_template

from app.controllers.auth_controller import role_required
from app.models.course import search_courses, prerequisites
from app.models.section import sections


course_bp = Blueprint('course', __name__)


@course_bp.get('/courses')
@role_required('student')
def catalog():

    # Search and filter courses based on the student's input
    rows = search_courses(
        request.args.get('q', ''),
        request.args.get('credits', ''),
        request.args.get('sort', 'code')
    )

    # Get the selected course ID
    selected = request.args.get('selected', type=int)

    # Display courses, section details, and prerequisites
    return render_template(
        'courses.html',
        courses=rows,
        selected=selected,
        details=sections(selected) if selected else [],
        prereqs={
            r['course_id']: prerequisites(r['course_id'])
            for r in rows
        }
    )