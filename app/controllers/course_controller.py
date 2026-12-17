from app.repositories.factory import repositories
from flask import Blueprint, request, render_template
from app.controllers.auth_controller import role_required


course_bp = Blueprint('course', __name__)


@course_bp.get('/courses')
@role_required('student')
def catalog():

    # Search and filter available courses
    rows = repositories().course.search_courses(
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
        details=repositories().section.sections(selected) if selected else [],
        prereqs={
            r['course_id']: repositories().course.prerequisites(r['course_id'])
            for r in rows
        }
    )