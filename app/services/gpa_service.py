from app.db import get_db


# Demonstration scale: confirm official institutional scale before deployment.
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


def latest_grades(student_id):

    # Get completed courses and their grades in chronological order
    rows = get_db().execute(
        "SELECT s.course_id, c.credit_hours, e.grade "
        "FROM Enrollments e "
        "JOIN Sections s USING(section_id) "
        "JOIN Courses c USING(course_id) "
        "JOIN Semesters m USING(semester_id) "
        "WHERE e.student_id=? "
        "AND e.status='Completed' "
        "AND e.grade IS NOT NULL "
        "ORDER BY m.year, "
        "CASE m.semester_name "
        "WHEN 'Spring' THEN 1 "
        "WHEN 'Summer' THEN 2 "
        "WHEN 'Fall' THEN 3 "
        "ELSE 0 END, e.enrollment_id",
        (student_id,)
    )

    # Keep the latest valid grade for each course
    return {
        r['course_id']: r
        for r in rows
        if r['grade'] in POINTS
    }


def cgpa(student_id):

    # Get the latest grades and calculate the total credit hours
    rows = list(latest_grades(student_id).values())
    credits = sum(r['credit_hours'] for r in rows)

    # Calculate the cumulative GPA
    return (
        sum(POINTS[r['grade']] * r['credit_hours'] for r in rows) / credits
        if credits else None
    )