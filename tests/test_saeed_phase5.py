from datetime import datetime

import pytest
from werkzeug.datastructures import MultiDict

from app import create_app
from app.db import get_db
from app.models.enrollment import active_sections
from app.services.forecast_service import compare_scenarios, prediction_context, calculate_scenario
from app.services.gpa_service import cgpa, semester_gpa, weighted_gpa
from app.services.grade_service import record_grade
from app.services.plan_service import save_draft
from app.services.registration_service import drop_enrollment, register
from app.services.transcript_service import transcript
from app.services.transcript_pdf import transcript_pdf
from database.seed import seed


@pytest.fixture
def app(tmp_path):
    application = create_app({
        'TESTING': True,
        'DATABASE': tmp_path / 'saeed.db',
        'SECRET_KEY': 'test-saeed'
    })

    with application.app_context():
        seed()
        db = get_db()
        db.execute(
            """
            INSERT INTO Students(student_id, name, email, password_hash, program_id)
            SELECT 2, 'Other Student', 'other@example.com', password_hash, program_id
            FROM Students WHERE student_id = 1
            """
        )
        db.commit()

    return application


def client_for(app, student_id=1, role='student'):
    client = app.test_client()

    with client.session_transaction() as session:
        session.update(user_id=student_id, role=role, name='Test User', csrf='test')

    return client


def past_semester():
    db = get_db()
    year = datetime.now().year - 1

    db.execute(
        "INSERT OR IGNORE INTO Semesters(semester_name, year) VALUES('Spring', ?)",
        (year,)
    )

    semester_id = db.execute(
        "SELECT semester_id FROM Semesters WHERE semester_name='Spring' AND year=?",
        (year,)
    ).fetchone()[0]

    db.commit()
    return semester_id


def past_section(course_id, semester_id):
    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO Sections(course_id, semester_id, section_number,
                             capacity, enrolled_count, day, start_time, end_time)
        VALUES (?, ?, 1, 20, 0, 'Sunday', '09:00', '10:30')
        """,
        (course_id, semester_id)
    )
    db.commit()
    return cursor.lastrowid


def completed_attempt(course_id, grade, student_id=1):
    semester_id = past_semester()
    section_id = past_section(course_id, semester_id)
    db = get_db()

    cursor = db.execute(
        """
        INSERT INTO Enrollments(student_id, section_id, status, grade)
        VALUES (?, ?, 'Completed', ?)
        """,
        (student_id, section_id, grade)
    )
    db.commit()
    return cursor.lastrowid


def complete_current(section_id, grade):
    assert register(1, section_id) == []
    enrollment_id = next(
        row['enrollment_id']
        for row in active_sections(1)
        if row['section_id'] == section_id
    )
    record_grade(enrollment_id, grade)
    return enrollment_id


def test_weighted_gpa_uses_credits_and_counts_f():
    rows = [
        {'grade': 'A', 'credit_hours': 3},
        {'grade': 'F', 'credit_hours': 4},
        {'grade': 'unknown', 'credit_hours': 10}
    ]

    assert weighted_gpa(rows) == pytest.approx(12 / 7)
    assert weighted_gpa([]) is None
    assert weighted_gpa([{'grade': 'F', 'credit_hours': 3}]) == 0


def test_semester_gpa_is_none_without_grades(app):
    with app.app_context():
        assert register(1, 1) == []
        assert semester_gpa(1, 1) is None
        assert cgpa(1) is None


def test_actual_semester_gpa_recalculates_after_grade_edit(app):
    with app.app_context():
        enrollment_id = complete_current(1, 'A')
        complete_current(4, 'C')

        assert semester_gpa(1, 1) == 3
        assert cgpa(1) == 3

        record_grade(enrollment_id, 'F')
        assert semester_gpa(1, 1) == 1
        assert cgpa(1) == 1


def test_transcript_preserves_semester_gpa_and_latest_cgpa(app):
    with app.app_context():
        completed_attempt(1, 'A')
        completed_attempt(3, 'B')
        current_id = complete_current(1, 'F')

        result = transcript(1)

        assert len(result['groups']) == 2
        current, old = result['groups']

        assert current['semester_gpa'] == 0
        assert old['semester_gpa'] == pytest.approx(24 / 7)
        assert current['cgpa_through_semester'] == pytest.approx(12 / 7)
        assert old['cgpa_through_semester'] == pytest.approx(24 / 7)
        assert result['current_cgpa'] == pytest.approx(12 / 7)
        assert result['graded_attempts'] == 3
        assert result['cgpa_credits'] == 7
        assert current['records'][0]['enrollment_id'] == current_id
        assert current['records'][0]['counts_in_cgpa']
        assert current['records'][0]['repeat']


def test_transcript_includes_active_and_dropped_without_grade_points(app):
    with app.app_context():
        assert register(1, 1) == []
        enrollment_id = active_sections(1)[0]['enrollment_id']
        assert drop_enrollment(1, enrollment_id) == []
        assert register(1, 4) == []

        result = transcript(1)
        rows = result['groups'][0]['records']

        assert {row['status'] for row in rows} == {'Active', 'Dropped'}
        assert all(row['points'] is None for row in rows)
        assert result['current_cgpa'] is None


def test_transcript_filter_has_correct_historical_gpa(app):
    with app.app_context():
        completed_attempt(1, 'A')
        old_semester = past_semester()
        complete_current(1, 'C')

        result = transcript(1, old_semester)
        assert len(result['groups']) == 1
        assert result['groups'][0]['semester_gpa'] == 4
        assert result['groups'][0]['cgpa_through_semester'] == 4
        assert result['current_cgpa'] == 2

        with pytest.raises(LookupError):
            transcript(1, 99999)


def test_transcript_pdf_is_valid(app):
    with app.app_context():
        completed_attempt(1, 'A')
        output = transcript_pdf(transcript(1))
        assert output.read(5) == b'%PDF-'


def test_prediction_comparison_handles_repeat_and_does_not_write(app):
    with app.app_context():
        completed_attempt(1, 'A')
        completed_attempt(3, 'B')
        plan_id = save_draft(1, 1, [1, 4])
        db = get_db()
        before = db.total_changes

        context = prediction_context(1, plan_id)
        results = compare_scenarios(context, {1: 'C', 4: 'A'}, {1: 'F', 4: 'B'})

        assert results['a']['semester_gpa'] == 3
        assert results['a']['cgpa'] == 3
        assert results['b']['semester_gpa'] == 1.5
        assert results['b']['cgpa'] == pytest.approx(2.1)
        assert results['cgpa_difference'] == pytest.approx(0.9)
        assert results['semester_difference'] == 1.5
        assert cgpa(1) == pytest.approx(24 / 7)
        assert db.total_changes == before


def test_prediction_for_new_student_without_official_grades(app):
    with app.app_context():
        plan_id = save_draft(1, 1, [1, 3])
        context = prediction_context(1, plan_id)

        result = calculate_scenario(context, {1: 'A', 3: 'B'})

        assert context['current_cgpa'] is None
        assert result['semester_gpa'] == pytest.approx(24 / 7)
        assert result['cgpa'] == pytest.approx(24 / 7)


def test_prediction_combines_existing_current_official_grades(app):
    with app.app_context():
        complete_current(4, 'B')
        plan_id = save_draft(1, 1, [4, 2])

        context = prediction_context(1, plan_id)

        assert [row['course_id'] for row in context['courses']] == [2]
        assert [row['course_id'] for row in context['already_completed']] == [4]

        result = calculate_scenario(context, {2: 'A'})
        assert result['semester_gpa'] == 3.5
        assert result['cgpa'] == 3.5


def test_old_plan_prediction_does_not_replace_later_official_grades(app):
    with app.app_context():
        completed_attempt(1, 'A')
        old_semester = past_semester()
        old_section = past_section(4, old_semester)
        plan_id = save_draft(1, old_semester, [old_section])
        complete_current(1, 'F')

        result = calculate_scenario(prediction_context(1, plan_id), {4: 'B'})

        assert result['cgpa'] == 3.5
        assert cgpa(1) == 0


def test_prediction_rejects_invalid_missing_and_extra_grades(app):
    with app.app_context():
        plan_id = save_draft(1, 1, [1])
        context = prediction_context(1, plan_id)

        for invalid in [{}, {1: 'Z'}, {1: 'A', 4: 'A'}]:
            with pytest.raises(ValueError):
                calculate_scenario(context, invalid)

        empty_plan = save_draft(1, 1, [])
        with pytest.raises(ValueError):
            calculate_scenario(prediction_context(1, empty_plan), {})


def test_prediction_ownership_and_invalid_plan(app):
    with app.app_context():
        plan_id = save_draft(1, 1, [1])

        with pytest.raises(LookupError):
            prediction_context(2, plan_id)
        with pytest.raises(LookupError):
            prediction_context(1, 99999)


def test_prediction_route_renders_empty_state_and_calculation(app):
    client = client_for(app)
    response = client.get('/student/gpa-prediction')
    assert response.status_code == 200
    assert b'No saved semester plan' in response.data

    with app.app_context():
        plan_id = save_draft(1, 1, [1, 4])

    response = client.get(f'/student/gpa-prediction?plan_id={plan_id}')
    assert b'CSAI101' in response.data
    assert b'MATH102' in response.data

    response = client.post('/student/gpa-prediction', data={
        'csrf': 'test',
        'plan_id': str(plan_id),
        'a_1': 'A',
        'a_4': 'A',
        'b_1': 'B',
        'b_4': 'B'
    })

    assert response.status_code == 200
    assert b'Prediction results' in response.data
    assert b'4.00' in response.data
    assert b'3.00' in response.data


def test_prediction_route_rejects_tampered_and_duplicate_fields(app):
    with app.app_context():
        plan_id = save_draft(1, 1, [1])

    client = client_for(app)
    data = {
        'csrf': 'test',
        'plan_id': str(plan_id),
        'a_1': 'A',
        'b_1': 'C',
        'a_2': 'A'
    }
    response = client.post('/student/gpa-prediction', data=data)
    assert b'The draft was changed or a grade selection is missing' in response.data
    assert b'Prediction results' not in response.data

    response = client.post('/student/gpa-prediction', data=MultiDict([
        ('csrf', 'test'), ('plan_id', str(plan_id)),
        ('a_1', 'A'), ('a_1', 'F'), ('b_1', 'B')
    ]))
    assert b'Enter one grade per course and scenario' in response.data


def test_transcript_routes_filter_and_protect_privacy(app):
    with app.app_context():
        completed_attempt(1, 'A')
        plan_id = save_draft(1, 1, [1])
        semester_id = past_semester()

    student = client_for(app)
    other = client_for(app, 2)
    response = student.get(f'/student/transcript?semester_id={semester_id}')
    assert response.status_code == 200
    assert b'CSAI101' in response.data
    assert b'4.00' in response.data

    assert b'CSAI101' not in other.get('/student/transcript?student_id=1').data
    assert other.get(f'/student/transcript?semester_id={semester_id}').status_code == 404
    assert other.get(f'/student/gpa-prediction?plan_id={plan_id}').status_code == 404
    assert other.post('/student/gpa-prediction', data={
        'csrf': 'test', 'plan_id': str(plan_id), 'a_1': 'A', 'b_1': 'F'
    }).status_code == 404

    response = student.get(f'/student/transcript.pdf?semester_id={semester_id}')
    assert response.status_code == 200
    assert response.mimetype == 'application/pdf'
    assert response.data.startswith(b'%PDF-')
    assert 'attachment' in response.headers['Content-Disposition']
    assert 'no-store' in response.headers['Cache-Control']


def test_new_routes_require_login_role_and_csrf(app):
    anonymous = app.test_client()
    student = client_for(app)
    admin = client_for(app, role='admin')

    for path in ('/student/transcript', '/student/transcript.pdf', '/student/gpa-prediction'):
        assert anonymous.get(path).status_code == 302
        assert admin.get(path).status_code == 403

    assert student.post('/student/gpa-prediction', data={'plan_id': '1'}).status_code == 400
    assert admin.post('/student/gpa-prediction', data={'csrf': 'test', 'plan_id': '1'}).status_code == 403
    assert student.get('/student/transcript?semester_id=bad').status_code == 400
    assert student.get('/student/gpa-prediction?plan_id=bad').status_code == 400
