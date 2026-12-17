from flask import Blueprint, session, render_template
from app.controllers.auth_controller import role_required
from app.services.academic_service import graduation_progress, recommended_courses


academic_bp = Blueprint('academic', __name__)


@academic_bp.get('/student/progress')
@role_required('student')
def progress():
    result = graduation_progress(session['user_id'])
    return render_template('academic/progress.html', progress=result)


@academic_bp.get('/student/recommendations')
@role_required('student')
def recommendations():
    courses = recommended_courses(session['user_id'])
    return render_template('academic/recommendations.html', recommendations=courses)
