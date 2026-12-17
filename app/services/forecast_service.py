from app.repositories.factory import repositories


from app.services.gpa_service import (
    POINTS,
    latest_by_course,
    recognized_attempts,
    semester_key,
    weighted_gpa
)


def prediction_context(student_id, plan_id):
    draft = repositories().forecast.forecast_draft(student_id, plan_id)

    if draft is None:
        raise LookupError('Draft not found.')

    semester = draft['semester']
    official = recognized_attempts(repositories().grade.official_attempts(student_id))

    # A forecast for an earlier term must not replace later official grades.
    history = [
        row for row in official
        if semester_key(row) <= semester_key(semester)
    ]

    current_semester = [
        row for row in history
        if row['semester_id'] == semester['semester_id']
    ]

    completed_ids = {row['course_id'] for row in current_semester}
    courses = []
    already_completed = []

    for course in draft['courses']:
        if course['course_id'] in completed_ids:
            already_completed.append(course)
        else:
            courses.append(course)

    return {
        'plan_id': draft['plan_id'],
        'semester': semester,
        'courses': courses,
        'already_completed': already_completed,
        'official_this_semester': current_semester,
        'history': history,
        'current_cgpa': weighted_gpa(list(latest_by_course(official).values())),
        'baseline_cgpa': weighted_gpa(list(latest_by_course(history).values()))
    }


def calculate_scenario(context, expected_grades):
    courses = context['courses']

    if not courses:
        raise ValueError('Add an ungraded course to the draft to make a prediction.')

    expected_ids = {course['course_id'] for course in courses}

    if set(expected_grades) != expected_ids:
        raise ValueError('Enter exactly one expected grade for each planned course.')

    hypothetical = []

    for course in courses:
        grade = expected_grades[course['course_id']]

        if grade not in POINTS:
            raise ValueError('Select a valid expected grade for each course.')

        hypothetical.append({
            'course_id': course['course_id'],
            'credit_hours': course['credit_hours'],
            'grade': grade
        })

    # Official grades already recorded this semester are still part of its GPA.
    semester_rows = context['official_this_semester'] + hypothetical

    # Appending hypothetical attempts replaces earlier attempts in the CGPA only.
    cumulative = latest_by_course(context['history'] + hypothetical)

    return {
        'semester_gpa': weighted_gpa(semester_rows),
        'cgpa': weighted_gpa(list(cumulative.values())),
        'planned_credits': sum(row['credit_hours'] for row in hypothetical),
        'semester_graded_credits': sum(row['credit_hours'] for row in semester_rows)
    }


def compare_scenarios(context, scenario_a, scenario_b):
    result_a = calculate_scenario(context, scenario_a)
    result_b = calculate_scenario(context, scenario_b)

    return {
        'a': result_a,
        'b': result_b,
        'semester_difference': result_a['semester_gpa'] - result_b['semester_gpa'],
        'cgpa_difference': result_a['cgpa'] - result_b['cgpa']
    }
