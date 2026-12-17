from app.repositories.factory import repositories


# Sample grading scale; confirm the official university scale before deployment
POINTS = {
    'A+': 4,
    'A': 4,
    'A-': 3.7,
    'B+': 3.3,
    'B': 3,
    'B-': 2.7,
    'C+': 2.3,
    'C': 2,
    'C-': 1.7,
    'D+': 1.3,
    'D': 1,
    'F': 0
}


def recognized_attempts(rows):
    return [row for row in rows if row['grade'] in POINTS]


def weighted_gpa(rows):
    """Calculate credit-weighted GPA, including failing grades (zero points)."""
    valid = recognized_attempts(rows)
    credits = sum(row['credit_hours'] for row in valid)

    if not credits:
        return None

    total_points = sum(
        POINTS[row['grade']] * row['credit_hours']
        for row in valid
    )

    return total_points / credits


def latest_by_course(rows):
    """Rows must be ordered by academic semester and attempt chronology."""
    latest = {}

    for row in recognized_attempts(rows):
        latest[row['course_id']] = row

    return latest


def latest_grades(student_id):
    return latest_by_course(repositories().grade.official_attempts(student_id))


def cgpa(student_id):
    return weighted_gpa(list(latest_grades(student_id).values()))


def semester_gpa(student_id, semester_id):
    rows = [
        row for row in repositories().grade.official_attempts(student_id)
        if row['semester_id'] == semester_id
    ]

    return weighted_gpa(rows)


def semester_key(semester):
    order = {'Spring': 1, 'Summer': 2, 'Fall': 3}

    return (
        semester['year'],
        order.get(semester['semester_name'], 0),
        semester['semester_id']
    )


def recent_semester_summary(student_id):
    rows = recognized_attempts(repositories().grade.official_attempts(student_id))

    if not rows:
        return None

    term = rows[-1]
    term_rows = [row for row in rows if row['semester_id'] == term['semester_id']]

    return {
        'label': f"{term['semester_name']} {term['year']}",
        'gpa': weighted_gpa(term_rows)
    }
