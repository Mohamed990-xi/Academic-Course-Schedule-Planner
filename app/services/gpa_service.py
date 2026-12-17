from app.models.grade import official_attempts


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


# Retrieve the latest recognized grade for each completed course
def latest_grades(student_id):
    rows = official_attempts(student_id)

    return {
        r['course_id']: r
        for r in rows
        if r['grade'] in POINTS
    }


# Calculate the student's cumulative GPA
def cgpa(student_id):
    rows = list(latest_grades(student_id).values())

    # Calculate the total credit hours
    credits = sum(r['credit_hours'] for r in rows)

    # Calculate the credit-weighted GPA
    return (
        sum(POINTS[r['grade']] * r['credit_hours'] for r in rows) / credits
        if credits else None
    )
