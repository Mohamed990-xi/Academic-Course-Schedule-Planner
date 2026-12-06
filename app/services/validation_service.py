from app.db import get_db
from app.models.course import prerequisites
from app.models.enrollment import active_sections
from app.services.gpa_service import cgpa, latest_grades, POINTS
from datetime import datetime


# Validate the student's registration request
def validate(student_id, section):
    db = get_db()
    errors = []

    # Check whether the registration period is open
    period = db.execute(
        'SELECT * FROM AddDropPeriods WHERE semester_id=?',
        (section['semester_id'],)
    ).fetchone()

    now = datetime.now()

    if not period or not (
        datetime.fromisoformat(period['start_datetime'])
        <= now
        <= datetime.fromisoformat(period['end_datetime'])
    ):
        errors.append('Registration period is closed.')

    # Check section capacity
    if section['enrolled_count'] >= section['capacity']:
        errors.append('Section is full.')

    # Check whether the student has passed all prerequisites
    grades = latest_grades(student_id)

    for p in prerequisites(section['course_id']):
        if (
            p['course_id'] not in grades
            or POINTS[grades[p['course_id']]['grade']] <= 0
        ):
            errors.append('Missing prerequisite: ' + p['course_code'])

    # Retrieve active enrollments for the same semester
    active = [
        r for r in active_sections(student_id)
        if r['semester_id'] == section['semester_id']
    ]

    # Prevent duplicate course registration
    if any(r['course_id'] == section['course_id'] for r in active):
        errors.append('Course already registered.')

    # Check for overlapping class times
    if any(
        r['day'] == section['day']
        and r['start_time'] < section['end_time']
        and section['start_time'] < r['end_time']
        for r in active
    ):
        errors.append('Timetable conflict.')

    # Determine the credit limit based on the student's CGPA
    gpa = cgpa(student_id)
    limit = 20 if gpa is not None and gpa >= 2 else 13

    # Check whether registration exceeds the allowed credit limit
    if sum(r['credit_hours'] for r in active) + section['credit_hours'] > limit:
        errors.append(f'Credit limit exceeded ({limit}).')

    return errors