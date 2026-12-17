from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Barrier

import pytest

from app import create_app
from app.db import get_db
from app.models.enrollment import active_sections
from app.models.grade import official_attempts
from app.models.review import student_requests
from app.services.academic_service import graduation_progress
from app.services.gpa_service import cgpa
from app.services.grade_service import (
    grade_management_rows,
    record_grade,
    update_graduation_requirement
)
from app.services.registration_service import register, drop_enrollment
from app.services.review_service import decide_request, submit_request
from database.seed import seed


@pytest.fixture
def app(tmp_path):
    application = create_app({
        'TESTING': True,
        'DATABASE': tmp_path / 'salma.db',
        'SECRET_KEY': 'test-salma'
    })

    with application.app_context():
        seed()
        db = get_db()
        db.execute(
            """
            INSERT INTO Students(student_id, name, email, password_hash, program_id)
            SELECT 2, 'Second Student', 'another@example.com', password_hash, program_id
            FROM Students WHERE student_id = 1
            """
        )
        db.execute(
            """
            INSERT INTO Administrators(admin_id, name, email, password_hash)
            SELECT 2, 'Second Admin', 'second-admin@example.com', password_hash
            FROM Administrators WHERE admin_id = 1
            """
        )
        db.commit()

    return application


def signed_in(app, role, user_id=1):
    client = app.test_client()

    with client.session_transaction() as session:
        session.update(user_id=user_id, role=role, name='Test User', csrf='test')

    return client


def register_course(student_id=1, section_id=1):
    assert register(student_id, section_id) == []
    return active_sections(student_id)[0]['enrollment_id']


def enrollment_state(enrollment_id):
    return get_db().execute(
        """
        SELECT e.status, e.grade, s.enrolled_count
        FROM Enrollments e JOIN Sections s USING(section_id)
        WHERE e.enrollment_id = ?
        """,
        (enrollment_id,)
    ).fetchone()


def historical_attempt(grade='A'):
    db = get_db()
    db.execute(
        "INSERT INTO Semesters(semester_name, year) VALUES('Spring', ?)",
        (datetime.now().year - 1,)
    )
    semester_id = db.execute(
        "SELECT semester_id FROM Semesters WHERE semester_name='Spring' AND year=?",
        (datetime.now().year - 1,)
    ).fetchone()[0]

    section = db.execute(
        """
        INSERT INTO Sections(course_id, semester_id, section_number,
                             capacity, enrolled_count, day, start_time, end_time)
        VALUES (1, ?, 1, 20, 0, 'Sunday', '09:00', '10:30')
        """,
        (semester_id,)
    )

    enrollment = db.execute(
        """
        INSERT INTO Enrollments(student_id, section_id, status, grade)
        VALUES(1, ?, 'Completed', ?)
        """,
        (section.lastrowid, grade)
    )
    db.commit()
    return enrollment.lastrowid


def test_grade_completes_active_enrollment_and_updates_cgpa(app):
    with app.app_context():
        enrollment_id = register_course()
        record_grade(enrollment_id, 'b+')

        assert tuple(enrollment_state(enrollment_id)) == ('Completed', 'B+', 0)
        assert not active_sections(1)
        assert cgpa(1) == pytest.approx(3.3)
        assert graduation_progress(1)['earned'] == 3


def test_grade_correction_does_not_release_another_seat(app):
    with app.app_context():
        enrollment_id = register_course()
        register_course(student_id=2)

        record_grade(enrollment_id, 'C')
        assert tuple(enrollment_state(enrollment_id)) == ('Completed', 'C', 1)

        record_grade(enrollment_id, 'A')
        assert tuple(enrollment_state(enrollment_id)) == ('Completed', 'A', 1)
        assert cgpa(1) == 4


def test_invalid_grade_preserves_active_record(app):
    with app.app_context():
        enrollment_id = register_course()
        with pytest.raises(ValueError, match='valid official grade'):
            record_grade(enrollment_id, 'Z')

        assert tuple(enrollment_state(enrollment_id)) == ('Active', None, 1)


def test_dropped_and_nonexistent_attempts_cannot_be_graded(app):
    with app.app_context():
        enrollment_id = register_course()
        assert drop_enrollment(1, enrollment_id) == []

        with pytest.raises(ValueError, match='dropped enrollment'):
            record_grade(enrollment_id, 'A')

        with pytest.raises(ValueError, match='not found'):
            record_grade(99999, 'A')

        assert tuple(enrollment_state(enrollment_id)) == ('Dropped', None, 0)


def test_failed_grade_transaction_retains_record(app):
    with app.app_context():
        enrollment_id = register_course()
        db = get_db()
        db.execute('UPDATE Sections SET enrolled_count=0 WHERE section_id=1')
        db.commit()

        with pytest.raises(ValueError, match='inconsistent'):
            record_grade(enrollment_id, 'A')

        assert tuple(enrollment_state(enrollment_id)) == ('Active', None, 0)


def test_repeat_preserves_original_semesters_and_latest_grade_wins(app):
    with app.app_context():
        old_id = historical_attempt()
        new_id = register_course()
        record_grade(new_id, 'F')

        attempts = official_attempts(1)
        assert [row['enrollment_id'] for row in attempts] == [old_id, new_id]
        assert [row['grade'] for row in attempts] == ['A', 'F']
        assert attempts[0]['year'] < attempts[1]['year']
        assert cgpa(1) == 0
        assert graduation_progress(1)['earned'] == 3

        record_grade(old_id, 'B')
        assert cgpa(1) == 0

        record_grade(new_id, 'A-')
        assert cgpa(1) == pytest.approx(3.7)
        assert graduation_progress(1)['earned'] == 3


def test_grade_management_indicates_repeat_across_semester_filters(app):
    with app.app_context():
        old_id = historical_attempt('A')
        new_id = register_course()
        record_grade(new_id, 'C')

        all_rows = grade_management_rows(student_id=1)
        indexed = {record['enrollment_id']: record for record in all_rows}
        assert indexed[new_id]['latest_for_cgpa']
        assert not indexed[old_id]['latest_for_cgpa']
        assert indexed[new_id]['official_attempts'] == 2
        assert indexed[old_id]['official_attempts'] == 2

        filtered = grade_management_rows(
            student_id=1, semester_id=indexed[old_id]['semester_id']
        )
        assert filtered[0]['enrollment_id'] == old_id
        assert not filtered[0]['latest_for_cgpa']


def test_completed_course_cannot_register_again_in_the_same_semester(app):
    with app.app_context():
        enrollment_id = register_course()
        record_grade(enrollment_id, 'F')
        assert 'Course already completed in this semester.' in register(1, 1)


def test_graduation_requirement_updates_student_progress(app):
    with app.app_context():
        historical_attempt()
        update_graduation_requirement(1, '120')
        result = graduation_progress(1)

        assert result['required'] == 120
        assert result['remaining'] == 117
        assert result['percentage'] == 2.5


def test_graduation_requirement_rejects_invalid_and_missing_values(app):
    with app.app_context():
        for value in ['0', '-1', 'not-a-number', '1.5', None]:
            with pytest.raises(ValueError):
                update_graduation_requirement(1, value)

        with pytest.raises(ValueError):
            update_graduation_requirement(99999, '120')

        assert graduation_progress(1)['required'] == 140


def test_submit_and_approve_review_request_without_registration_override(app):
    with app.app_context():
        identifier = submit_request(1, 'Registration review', 'Please review my prerequisite.')
        pending = student_requests(1)[0]
        assert pending['status'] == 'Pending'

        decide_request(identifier, 1, 'Approved', 'Please meet the academic advisor.')
        approved = student_requests(1)[0]

        assert approved['status'] == 'Approved'
        assert approved['admin_comment'] == 'Please meet the academic advisor.'
        assert get_db().execute('SELECT COUNT(*) FROM Enrollments').fetchone()[0] == 0
        assert 'Missing prerequisite' in register(1, 2)[0]


def test_request_validation_and_duplicate_decisions(app):
    with app.app_context():
        with pytest.raises(ValueError):
            submit_request(1, 'Invalid type', 'Reason')

        with pytest.raises(ValueError):
            submit_request(1, 'Grade review', '   ')

        with pytest.raises(ValueError):
            submit_request(1, 'Grade review', 'x' * 1001)

        identifier = submit_request(1, 'Grade review', 'Please review my recorded grade.')

        with pytest.raises(ValueError):
            decide_request(identifier, 1, 'Approved', '')

        with pytest.raises(ValueError):
            decide_request(identifier, 1, 'Pending', 'Not a decision')

        decide_request(identifier, 1, 'Rejected', 'Insufficient information.')

        with pytest.raises(ValueError, match='already been reviewed'):
            decide_request(identifier, 2, 'Approved', 'Second response.')

        assert student_requests(1)[0]['status'] == 'Rejected'


def test_concurrent_decisions_only_allow_one_admin(app):
    with app.app_context():
        identifier = submit_request(1, 'Grade review', 'Review this attempt.')

    barrier = Barrier(2)

    def review(worker):
        admin_id, status = worker

        with app.app_context():
            barrier.wait(timeout=5)
            try:
                decide_request(identifier, admin_id, status, 'Reviewed.')
            except ValueError:
                return False

            return True

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(review, [(1, 'Approved'), (2, 'Rejected')]))

    assert outcomes.count(True) == 1
    with app.app_context():
        row = get_db().execute(
            'SELECT status, admin_id FROM ReviewRequests WHERE request_id=?',
            (identifier,)
        ).fetchone()

        assert row['status'] == ('Approved' if row['admin_id'] == 1 else 'Rejected')


def test_actual_grade_and_program_routes(app):
    with app.app_context():
        enrollment_id = register_course()

    admin = signed_in(app, 'admin')
    grade_url = f'/admin/grades/{enrollment_id}'

    assert admin.get('/admin/grades').status_code == 200
    assert admin.get('/admin/graduation').status_code == 200
    assert admin.post(grade_url, data={'grade': 'A'}).status_code == 400

    response = admin.post(
        grade_url, data={'csrf': 'test', 'grade': 'A'}, follow_redirects=True
    )

    assert b'Official grade saved' in response.data
    assert b'Latest grade' in response.data

    response = admin.post(
        '/admin/graduation/1',
        data={'csrf': 'test', 'credits': '125'},
        follow_redirects=True
    )
    assert b'Graduation requirement saved' in response.data

    with app.app_context():
        assert cgpa(1) == 4
        assert graduation_progress(1)['required'] == 125


def test_student_requests_are_scoped_and_admin_can_decide(app):
    student = signed_in(app, 'student')
    other_student = signed_in(app, 'student', 2)
    admin = signed_in(app, 'admin')

    response = student.post(
        '/student/requests',
        data={
            'request_type': 'Grade review',
            'reason': 'Private grade question',
            'student_id': '2',
            'csrf': 'test'
        },
        follow_redirects=True
    )
    assert b'Private grade question' in response.data
    assert b'Private grade question' not in other_student.get('/student/requests').data
    assert b'Private grade question' in admin.get('/admin/requests').data

    with app.app_context():
        identifier = student_requests(1)[0]['request_id']

    url = f'/admin/requests/{identifier}/decision'
    assert admin.post(url, data={'decision': 'Approved'}).status_code == 400

    response = admin.post(
        url,
        data={'csrf': 'test', 'decision': 'Approved', 'comment': 'Visit the academic office.'},
        follow_redirects=True
    )
    assert b'Request decision saved' in response.data
    assert b'Visit the academic office.' in student.get('/student/requests').data
    assert b'Visit the academic office.' not in other_student.get('/student/requests').data


def test_grade_and_review_roles(app):
    anonymous = app.test_client()
    student = signed_in(app, 'student')
    admin = signed_in(app, 'admin')

    for path in ('/admin/grades', '/admin/graduation', '/admin/requests'):
        assert anonymous.get(path).status_code == 302
        assert student.get(path).status_code == 403

    assert admin.get('/student/requests').status_code == 403
    assert anonymous.get('/student/requests').status_code == 302
    assert student.post('/admin/grades/1', data={'csrf': 'test', 'grade': 'A'}).status_code == 403
    assert student.post('/admin/graduation/1', data={'csrf': 'test', 'credits': '1'}).status_code == 403
    assert student.post('/admin/requests/1/decision', data={'csrf': 'test'}).status_code == 403
    assert student.post('/student/requests').status_code == 400
