from app.repositories.factory import repositories

from app.services.gpa_service import (
    POINTS,
    latest_by_course,
    semester_key,
    weighted_gpa
)


def transcript(student_id, semester_id=None):
    student = repositories().grade.transcript_identity(student_id)

    if student is None:
        raise LookupError('Student not found.')

    records = repositories().grade.grade_records(student_id)
    official = [
        row for row in records
        if row['status'] == 'Completed' and row['grade'] in POINTS
    ]

    latest = latest_by_course(official)
    attempt_counts = {}

    for row in official:
        course_id = row['course_id']
        attempt_counts[course_id] = attempt_counts.get(course_id, 0) + 1

    # Group all attempts (including active and dropped attempts) by semester.
    groups = {}

    for record in records:
        term_id = record['semester_id']

        if term_id not in groups:
            groups[term_id] = {
                'semester_id': term_id,
                'semester_name': record['semester_name'],
                'year': record['year'],
                'records': []
            }

        row = dict(record)
        is_graded = row['status'] == 'Completed' and row['grade'] in POINTS
        row['points'] = POINTS[row['grade']] if is_graded else None
        row['grade_display'] = row['grade'] if is_graded else None
        row['repeat'] = attempt_counts.get(row['course_id'], 0) > 1
        latest_row = latest.get(row['course_id'])
        row['counts_in_cgpa'] = bool(
            is_graded and latest_row
            and latest_row['enrollment_id'] == row['enrollment_id']
        )
        groups[term_id]['records'].append(row)

    all_groups = sorted(groups.values(), key=semester_key, reverse=True)

    if semester_id is not None and semester_id not in groups:
        raise LookupError('No academic record for this semester.')

    for group in all_groups:
        graded = [
            row for row in official
            if row['semester_id'] == group['semester_id']
        ]
        prior = [
            row for row in official
            if semester_key(row) <= semester_key(group)
        ]

        group['semester_gpa'] = weighted_gpa(graded)
        group['cgpa_through_semester'] = weighted_gpa(
            list(latest_by_course(prior).values())
        )
        group['graded_credits'] = sum(row['credit_hours'] for row in graded)
        group['records'].sort(key=lambda row: (row['course_code'], row['enrollment_id']))

    selected_groups = [
        group for group in all_groups
        if semester_id is None or group['semester_id'] == semester_id
    ]

    return {
        'student': student,
        'semesters': all_groups,
        'groups': selected_groups,
        'semester_id': semester_id,
        'current_cgpa': weighted_gpa(list(latest.values())),
        'cgpa_credits': sum(row['credit_hours'] for row in latest.values()),
        'graded_attempts': len(official)
    }
