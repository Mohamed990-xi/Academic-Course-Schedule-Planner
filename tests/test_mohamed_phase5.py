from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Barrier

import pytest
from werkzeug.security import check_password_hash

from app import create_app
from app.db import get_db
from app.models.enrollment import active_sections
from app.services.academic_service import graduation_progress, recommended_courses
from app.services.gpa_service import cgpa
from app.services.registration_service import register, drop_enrollment
from app.services.timetable_service import weekly_timetable, timetable_pdf
from database.seed import seed


@pytest.fixture
def app(tmp_path):
    application = create_app({
        'TESTING': True,
        'DATABASE': tmp_path / 'phase5.db',
        'SECRET_KEY': 'test-only'
    })

    with application.app_context():
        seed()
        db = get_db()
        db.execute(
            """
            INSERT INTO Students(student_id, name, email, password_hash, program_id)
            SELECT 2, 'Second Student', 'second@example.com', password_hash, program_id
            FROM Students WHERE student_id = 1
            """
        )
        db.commit()

    return application


def add_attempt(course_id, grade, year, student_id=1):
    """Create an isolated historical attempt in the temporary test database."""
    db = get_db()
    db.execute(
        "INSERT OR IGNORE INTO Semesters(semester_name, year) VALUES('Spring', ?)",
        (year,)
    )
    semester = db.execute(
        "SELECT semester_id FROM Semesters WHERE semester_name='Spring' AND year=?",
        (year,)
    ).fetchone()

    cursor = db.execute(
        """
        INSERT INTO Sections(course_id, semester_id, section_number,
                             capacity, enrolled_count, day, start_time, end_time)
        VALUES (?, ?, 1, 20, 0, 'Monday', '09:00', '10:30')
        """,
        (course_id, semester['semester_id'])
    )

    db.execute(
        """
        INSERT INTO Enrollments(student_id, section_id, status, grade)
        VALUES (?, ?, 'Completed', ?)
        """,
        (student_id, cursor.lastrowid, grade)
    )
    db.commit()


def enrollment_state(enrollment_id):
    return get_db().execute(
        """
        SELECT e.status, s.enrolled_count
        FROM Enrollments e
        JOIN Sections s USING(section_id)
        WHERE e.enrollment_id = ?
        """,
        (enrollment_id,)
    ).fetchone()


def register_demo_section():
    assert register(1, 1) == []
    return active_sections(1)[0]['enrollment_id']


def student_client(app, student_id=1):
    client = app.test_client()

    with client.session_transaction() as session:
        session.update(user_id=student_id, role='student', name='Test Student', csrf='test')

    return client


def test_drop_releases_seat_and_preserves_attempt(app):
    with app.app_context():
        enrollment_id = register_demo_section()
        assert drop_enrollment(1, enrollment_id) == []
        assert tuple(enrollment_state(enrollment_id)) == ('Dropped', 0)
        assert not active_sections(1)
        assert register(1, 1) == []


def test_duplicate_drop_is_rejected(app):
    with app.app_context():
        enrollment_id = register_demo_section()
        assert drop_enrollment(1, enrollment_id) == []
        assert drop_enrollment(1, enrollment_id)
        assert tuple(enrollment_state(enrollment_id)) == ('Dropped', 0)


def test_student_cannot_drop_another_students_enrollment(app):
    with app.app_context():
        enrollment_id = register_demo_section()
        assert drop_enrollment(2, enrollment_id)
        assert tuple(enrollment_state(enrollment_id)) == ('Active', 1)


def test_closed_period_blocks_drop(app):
    with app.app_context():
        enrollment_id = register_demo_section()
        db = get_db()
        db.execute(
            "UPDATE AddDropPeriods SET start_datetime='2000-01-01', end_datetime='2000-01-02'"
        )
        db.commit()

        assert 'Add/Drop period is closed.' in drop_enrollment(1, enrollment_id)
        assert tuple(enrollment_state(enrollment_id)) == ('Active', 1)


def test_failed_seat_release_rolls_back_drop(app):
    with app.app_context():
        enrollment_id = register_demo_section()
        db = get_db()

        # Simulate a corrupted pre-existing counter to exercise rollback.
        db.execute("UPDATE Sections SET enrolled_count=0 WHERE section_id=1")
        db.commit()

        assert drop_enrollment(1, enrollment_id)
        assert tuple(enrollment_state(enrollment_id)) == ('Active', 0)


def test_no_grades_means_zero_graduation_credits(app):
    with app.app_context():
        result = graduation_progress(1)
        assert result['earned'] == 0
        assert result['remaining'] == 140
        assert result['percentage'] == 0


def test_repeated_passed_course_counts_once(app):
    year = datetime.now().year

    with app.app_context():
        add_attempt(1, 'B', year - 2)
        add_attempt(1, 'A', year - 1)
        add_attempt(2, 'F', year - 1)

        result = graduation_progress(1)

        assert result['earned'] == 3
        assert result['remaining'] == 137
        assert len(result['courses']) == 1


def test_failed_repeat_updates_cgpa_but_not_earned_credits(app):
    year = datetime.now().year

    with app.app_context():
        add_attempt(1, 'A', year - 2)
        add_attempt(1, 'F', year - 1)

        assert cgpa(1) == 0
        assert graduation_progress(1)['earned'] == 3


def test_recommendations_require_all_prerequisites(app):
    year = datetime.now().year

    with app.app_context():
        db = get_db()

        # Software Engineering requires both Programming and Calculus.
        db.execute('INSERT INTO CoursePrerequisites VALUES(2, 3)')
        db.commit()

        def codes():
            return {item['course']['course_code'] for item in recommended_courses(1)}

        assert 'CSAI203' not in codes()

        add_attempt(1, 'B', year - 1)
        assert 'CSAI101' not in codes()
        assert 'CSAI203' not in codes()

        add_attempt(3, 'A', year - 1)
        assert 'CSAI203' in codes()
        assert 'MATH101' not in codes()
        assert register(1, 2) == []


def test_no_recommendations_when_all_courses_passed(app):
    with app.app_context():
        for course_id in range(1, 5):
            add_attempt(course_id, 'A', datetime.now().year - 1)

        assert recommended_courses(1) == []


def test_timetable_only_shows_active_enrollments(app):
    with app.app_context():
        enrollment_id = register_demo_section()
        assert register(1, 4) == []

        result = weekly_timetable(1, 1)

        assert result['total_credits'] == 6
        assert len(result['sections']) == 2
        assert result['rows'][0]['days']['Sunday'][0]['course_code'] == 'CSAI101'

        assert drop_enrollment(1, enrollment_id) == []
        updated = weekly_timetable(1, 1)

        assert [s['course_code'] for s in updated['sections']] == ['MATH102']
        assert weekly_timetable(2, 1)['sections'] == []


def test_timetable_pdf_has_valid_pdf_signature(app):
    with app.app_context():
        register_demo_section()
        output = timetable_pdf(weekly_timetable(1))
        assert output.read(5) == b'%PDF-'


def test_new_student_routes_render_and_protect_privacy(app):
    paths = [
        '/student/progress',
        '/student/recommendations',
        '/student/timetable',
        '/student/timetable.pdf'
    ]
    anonymous = app.test_client()
    admin = app.test_client()

    with admin.session_transaction() as session:
        session.update(user_id=1, role='admin', name='Admin', csrf='test')

    for path in paths:
        assert anonymous.get(path).status_code == 302
        assert admin.get(path).status_code == 403

    with app.app_context():
        register_demo_section()
        add_attempt(3, 'A', datetime.now().year - 1)

    student = student_client(app)
    other_student = student_client(app, 2)

    assert b'MATH101' in student.get('/student/progress').data
    assert b'MATH101' not in other_student.get('/student/progress').data
    assert student.get('/student/recommendations').status_code == 200
    assert b'CSAI101' in student.get('/student/timetable').data
    assert b'CSAI101' not in other_student.get('/student/timetable').data

    response = student.get('/student/timetable.pdf')
    assert response.status_code == 200
    assert response.mimetype == 'application/pdf'
    assert response.data.startswith(b'%PDF-')
    assert 'attachment' in response.headers['Content-Disposition']

    assert student.get('/student/timetable?semester_id=999999').status_code == 404
    assert student.get('/student/timetable?semester_id=bad').status_code == 400


def test_drop_route_requires_csrf_and_ownership(app):
    with app.app_context():
        enrollment_id = register_demo_section()

    owner = student_client(app)
    other = student_client(app, 2)
    url = f'/registration/drop/{enrollment_id}'

    assert owner.post(url).status_code == 400
    assert other.post(url, data={'csrf': 'test'}).status_code == 302

    with app.app_context():
        assert tuple(enrollment_state(enrollment_id)) == ('Active', 1)

    assert b'Course dropped successfully' in owner.post(
        url, data={'csrf': 'test'}, follow_redirects=True
    ).data

    with app.app_context():
        assert tuple(enrollment_state(enrollment_id)) == ('Dropped', 0)


def test_passwords_are_hashed(app):
    with app.app_context():
        stored = get_db().execute(
            'SELECT password_hash FROM Students WHERE student_id=1'
        ).fetchone()[0]

        assert stored != 'Student123'
        assert check_password_hash(stored, 'Student123')


def test_two_students_competing_for_last_seat(app):
    barrier = Barrier(2)

    def attempt(student_id):
        with app.app_context():
            barrier.wait(timeout=5)
            return register(student_id, 3)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, [1, 2]))

    assert sum(not errors for errors in results) == 1

    with app.app_context():
        db = get_db()
        capacity = db.execute(
            'SELECT capacity, enrolled_count FROM Sections WHERE section_id=3'
        ).fetchone()

        active = db.execute(
            "SELECT COUNT(*) FROM Enrollments WHERE section_id=3 AND status='Active'"
        ).fetchone()[0]

        assert capacity['capacity'] == capacity['enrolled_count'] == active == 1
