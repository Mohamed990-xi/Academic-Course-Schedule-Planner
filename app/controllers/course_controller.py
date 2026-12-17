from app.repositories.factory import repositories
from flask import Blueprint, request, render_template, session, flash, redirect, url_for
from app.controllers.auth_controller import role_required
from app.controllers.evolution_input import valid_id
from app.services.favorite_service import add_favorite, remove_favorite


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
        favorite_ids=repositories().favorite.ids_for_student(session['user_id']),
        selected=selected,
        details=repositories().section.sections(selected) if selected else [],
        prereqs={
            r['course_id']: repositories().course.prerequisites(r['course_id'])
            for r in rows
        }
    )


@course_bp.get('/student/favorites')
@role_required('student')
def favorites():
    courses = repositories().favorite.list_for_student(session['user_id'])
    return render_template('evolution/favorites.html', courses=courses)


@course_bp.post('/student/favorites/<int:course_id>/add')
@role_required('student')
def favorite_add(course_id):
    try:
        added = add_favorite(session['user_id'], valid_id(course_id))
        flash('Course saved to your favorites.' if added else 'Course already saved.', 'success')
    except ValueError as error:
        flash(str(error), 'error')

    return redirect(url_for('course.favorites'))


@course_bp.post('/student/favorites/<int:course_id>/remove')
@role_required('student')
def favorite_remove(course_id):
    removed = remove_favorite(session['user_id'], valid_id(course_id))
    flash('Course removed.' if removed else 'Favorite not found.', 'success' if removed else 'error')
    return redirect(url_for('course.favorites'))
