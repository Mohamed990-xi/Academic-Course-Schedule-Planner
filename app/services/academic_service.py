from app.repositories.factory import repositories

from app.services.gpa_service import POINTS


def passed_courses(student_id):
    """Count each successfully completed course once.

    A later failed repeat affects CGPA, not an already earned credit.
    The team should confirm this earned-credit interpretation separately
    from the SRS rule that the latest grade replaces earlier CGPA grades.
    """
    passed = {}

    for attempt in repositories().academic.completed_attempts(student_id):
        if POINTS.get(attempt['grade'], 0) > 0:
            passed[attempt['course_id']] = attempt

    return passed


def graduation_progress(student_id):
    program = repositories().academic.student_program(student_id)

    if program is None:
        raise ValueError('Student program not found.')

    courses = list(passed_courses(student_id).values())
    earned = sum(course['credit_hours'] for course in courses)
    required = program['required_graduation_credits']
    remaining = max(0, required - earned)
    percentage = min(100, round(earned / required * 100, 1))

    return {
        'program': program['program_name'],
        'courses': courses,
        'earned': earned,
        'required': required,
        'remaining': remaining,
        'percentage': percentage
    }


def recommended_courses(student_id):
    passed_ids = set(passed_courses(student_id))
    courses, requirements = repositories().academic.course_requirements()
    recommendations = []

    for course in courses:
        course_id = course['course_id']

        if course_id in passed_ids:
            continue

        prerequisites = requirements[course_id]

        if all(p['prerequisite_id'] in passed_ids for p in prerequisites):
            recommendations.append({
                'course': course,
                'prerequisites': prerequisites
            })

    return recommendations
