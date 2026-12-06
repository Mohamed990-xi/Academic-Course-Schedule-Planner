from datetime import datetime

from app.db import get_db
from app.services.gpa_service import POINTS, cgpa, latest_grades


# Registration is only allowed inside the semester's Add/Drop period
def period_is_open(section):
    period = get_db().execute(
        'SELECT * FROM AddDropPeriods WHERE semester_id=?',
        (section['semester_id'],)
    ).fetchone()

    if period is None:
        return False

    start = datetime.fromisoformat(period['start_datetime'])
    end = datetime.fromisoformat(period['end_datetime'])
    return start <= datetime.now() <= end


# Return the codes of the prerequisites the student has not passed
def missing_prerequisites(student_id, course_id):
    passed = latest_grades(student_id)

    rows = get_db().execute(
        'SELECT c.course_id, c.course_code FROM CoursePrerequisites p '
        'JOIN Courses c ON c.course_id = p.prerequisite_course_id '
        'WHERE p.course_id=?',
        (course_id,)
    ).fetchall()

    missing = []
    for row in rows:
        grade = passed.get(row['course_id'])
        if grade is None or POINTS[grade['grade']] <= 0:
            missing.append(row['course_code'])
    return missing


# Active sections of the student in the same semester as the new section
def active_in_semester(student_id, section):
    return get_db().execute(
        'SELECT s.*, c.credit_hours FROM Enrollments e '
        'JOIN Sections s USING(section_id) '
        'JOIN Courses c USING(course_id) '
        'WHERE e.student_id=? AND e.status=? AND s.semester_id=?',
        (student_id, 'Active', section['semester_id'])
    ).fetchall()


# Run every registration check and return the list of error messages
def validate(student_id, section):
    errors = []
    active = active_in_semester(student_id, section)

    if not period_is_open(section):
        errors.append('Registration period is closed.')

    for code in missing_prerequisites(student_id, section['course_id']):
        errors.append('Missing prerequisite: ' + code)

    # same day and the two time ranges overlap
    for other in active:
        if (other['section_id'] != section['section_id']
                and other['day'] == section['day']
                and other['start_time'] < section['end_time']
                and section['start_time'] < other['end_time']):
            errors.append('Timetable conflict.')
            break

    if section['enrolled_count'] >= section['capacity']:
        errors.append('Section is full.')

    gpa = cgpa(student_id)
    limit = 20 if gpa is not None and gpa >= 2 else 13
    credits = sum(other['credit_hours'] for other in active)
    if credits + section['credit_hours'] > limit:
        errors.append('Credit limit exceeded (' + str(limit) + ').')

    # the same course in another section of this semester
    for other in active:
        if other['course_id'] == section['course_id']:
            errors.append('Course already registered.')
            break

    return errors
