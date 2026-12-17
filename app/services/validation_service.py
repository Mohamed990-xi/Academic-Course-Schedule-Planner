from app.repositories.factory import repositories
from app.strategies.credit_limit import select_credit_limit


from app.services.gpa_service import cgpa
from app.services.academic_service import passed_courses
from datetime import datetime


# Validate the student's registration request
def validate(student_id, section):
    repo = repositories()
    errors = []

    # Check whether the registration period is open
    period = repo.enrollment.registration_period(section['semester_id'])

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
    passed = passed_courses(student_id)

    for p in repo.course.prerequisites(section['course_id']):
        if p['course_id'] not in passed:
            errors.append('Missing prerequisite: ' + p['course_code'])

    # Retrieve active enrollments for the same semester
    active = [
        r for r in repo.enrollment.active_sections(student_id)
        if r['semester_id'] == section['semester_id']
    ]

    # Prevent duplicate course registration
    if any(r['course_id'] == section['course_id'] for r in active):
        errors.append('Course already registered.')

    completed_this_semester = repo.enrollment.completed_in_semester(
        student_id, section['course_id'], section['semester_id']
    )

    if completed_this_semester:
        errors.append('Course already completed in this semester.')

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
    limit = select_credit_limit(gpa).maximum_credits()

    # Check whether registration exceeds the allowed credit limit
    if sum(r['credit_hours'] for r in active) + section['credit_hours'] > limit:
        errors.append(f'Credit limit exceeded ({limit}).')

    return errors
