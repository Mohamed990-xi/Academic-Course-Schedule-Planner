"""HTTP integration tests exercising real authentication and SQLite transactions."""
from urllib.parse import urlsplit, parse_qs

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.db import get_db
from app.repositories.factory import repositories
from database.seed import seed


@pytest.fixture
def application(tmp_path):
    app = create_app('testing', {
        'DATABASE': tmp_path / 'integration.db',
        'SECRET_KEY': 'integration-test-only'
    })

    with app.app_context():
        seed()
        db = get_db()
        db.execute(
            """
            INSERT INTO Students(student_id, name, email, password_hash, program_id)
            VALUES (2, 'Second Student', 'second@example.com', ?, 1)
            """,
            (generate_password_hash('Second123'),)
        )
        db.commit()

    return app


def csrf(client):
    with client.session_transaction() as session:
        return session['csrf']


def sign_in(app, role='student', second=False):
    client = app.test_client()
    assert client.get('/login').status_code == 200

    if role == 'admin':
        email, password = 'admin@example.com', 'Admin123'
    elif second:
        email, password = 'second@example.com', 'Second123'
    else:
        email, password = 'student@example.com', 'Student123'

    response = client.post('/login', data={
        'role': role,
        'email': email,
        'password': password,
        'csrf': csrf(client)
    }, follow_redirects=True)
    assert response.status_code == 200
    assert response.request.path == f'/{role}/dashboard'
    return client


def submit(client, path, fields=None, message=None):
    data = dict(fields or {})
    data['csrf'] = csrf(client)
    response = client.post(path, data=data, follow_redirects=True)
    assert response.status_code == 200

    if message is not None:
        assert message.encode() in response.data

    return response


def test_registration_waitlist_and_seat_notification_workflow(application):
    student = sign_in(application)
    other = sign_in(application, second=True)

    submit(student, '/registration/2', message='Missing prerequisite')
    submit(other, '/registration/3', message='Registration successful.')
    submit(student, '/student/waitlist/1/join', message='Seats are available.')
    submit(student, '/student/waitlist/3/join', message='You joined the waitlist.')
    submit(student, '/student/waitlist/3/join', message='already on this waitlist')
    submit(student, '/student/waitlist/3/cancel', message='Waitlist entry removed.')
    submit(student, '/student/waitlist/3/cancel', message='Waitlist entry not found.')
    submit(student, '/student/waitlist/3/join', message='You joined the waitlist.')

    with application.app_context():
        repo = repositories()
        assert repo.enrollment.section_for_registration(3)['enrolled_count'] == 1
        assert repo.waitlist.entries_for_student(1)[0]['position'] == 1
        assert repo.waitlist.has_entries(3)
        enrollment_id = repo.enrollment.active_sections(2)[0]['enrollment_id']

    submit(other, f'/registration/drop/{enrollment_id}', message='Course dropped successfully.')
    inbox = student.get('/student/notifications')
    assert b'<strong>Seat available</strong>' in inbox.data
    assert b'<strong>Seat available</strong>' not in other.get('/student/notifications').data

    submit(student, '/student/notifications/read-all', message='All notifications marked as read.')
    submit(student, '/registration/3', message='Registration successful.')

    with application.app_context():
        repo = repositories()
        assert repo.notification.unread_count(1) == 0
        assert not repo.waitlist.entries_for_student(1)
        assert not repo.waitlist.has_entries(3)
        assert repo.enrollment.section_for_registration(3)['enrolled_count'] == 1
        assert len(repo.enrollment.active_sections(1)) == 1


def test_review_rejection_and_read_all_are_private(application):
    student = sign_in(application)
    other = sign_in(application, second=True)
    admin = sign_in(application, role='admin')

    submit(student, '/student/requests', {
        'request_type': 'Invalid type', 'reason': 'test'
    }, 'Select a valid request type.')

    for client in (student, other):
        submit(client, '/student/requests', {
            'request_type': 'Grade review', 'reason': 'Review the recorded result.'
        }, 'Your academic review request has been submitted.')

    with application.app_context():
        repo = repositories()
        first = repo.review.student_requests(1)[0]['request_id']
        second = repo.review.student_requests(2)[0]['request_id']

    assert admin.get('/admin/requests?status=Unknown').status_code == 400
    for request_id in (first, second):
        submit(admin, f'/admin/requests/{request_id}/decision', {
            'decision': 'Rejected', 'comment': 'Verified the record.'
        }, 'Request decision saved.')

    submit(admin, f'/admin/requests/{first}/decision', {
        'decision': 'Approved', 'comment': 'Attempt to change the decision.'
    }, 'already been reviewed')

    submit(student, '/student/notifications/read-all', message='All notifications marked as read.')

    with application.app_context():
        repo = repositories()
        assert repo.notification.unread_count(1) == 0
        assert repo.notification.unread_count(2) == 1
        assert repo.review.student_requests(1)[0]['status'] == 'Rejected'


def test_admin_course_create_update_delete_and_validation(application):
    admin = sign_in(application, role='admin')
    url = '/admin/manage/courses'
    fields = {'course_code': 'TEST201', 'course_name': 'Test Course', 'credit_hours': '3'}

    submit(admin, url, fields, 'Changes saved.')
    submit(admin, url, fields, 'Change rejected')

    with application.app_context():
        course_id = next(
            row['course_id'] for row in repositories().admin.rows('courses')
            if row['course_code'] == 'TEST201'
        )

    changed = dict(fields, id=str(course_id), course_name='Updated Test Course')
    submit(admin, url, changed, 'Changes saved.')
    assert b'Updated Test Course' in admin.get(f'{url}?edit={course_id}').data

    submit(admin, url, dict(changed, credit_hours='0'), 'Numbers must be positive.')
    submit(admin, url, dict(changed, id='99999'), 'Record not found.')

    with application.app_context():
        course = next(row for row in repositories().admin.rows('courses') if row['course_id'] == course_id)
        assert course['course_name'] == 'Updated Test Course'
        assert course['credit_hours'] == 3

    submit(admin, url, {'action': 'delete', 'id': str(course_id)}, 'Changes saved.')
    assert b'Updated Test Course' not in admin.get(url).data
    assert admin.get('/admin/manage/not-a-domain').status_code == 404


def test_admin_prerequisite_create_remove_and_cycle_rejection(application):
    admin = sign_in(application, role='admin')
    url = '/admin/prerequisites'
    fields = {'course_id': '4', 'prerequisite_course_id': '3'}

    submit(admin, url, fields, 'Changes saved.')
    submit(admin, url, {'course_id': '3', 'prerequisite_course_id': '4'}, 'circular prerequisite')

    with application.app_context():
        rows = repositories().admin.prerequisite_rows()
        assert any(row['course_id'] == 4 and row['prerequisite_course_id'] == 3 for row in rows)
        assert not any(row['course_id'] == 3 and row['prerequisite_course_id'] == 4 for row in rows)

    submit(admin, url, dict(fields, action='delete'), 'Changes saved.')

    with application.app_context():
        rows = repositories().admin.prerequisite_rows()
        assert not any(row['course_id'] == 4 and row['prerequisite_course_id'] == 3 for row in rows)


def test_grade_and_graduation_invalid_submissions_preserve_data(application):
    student = sign_in(application)
    admin = sign_in(application, role='admin')
    submit(student, '/registration/1', message='Registration successful.')

    with application.app_context():
        enrollment_id = repositories().enrollment.active_sections(1)[0]['enrollment_id']
        original_credits = repositories().grade.programs()[0]['required_graduation_credits']

    assert admin.get('/admin/grades?student_id=1&semester_id=1').status_code == 200
    submit(admin, f'/admin/grades/{enrollment_id}', {
        'student_id': '1', 'semester_id': '1', 'grade': 'Z'
    }, 'Select a valid official grade.')

    submit(admin, '/admin/graduation/1', {'credits': '0'}, 'positive graduation credit')

    with application.app_context():
        repo = repositories()
        assert repo.grade.enrollment_for_grading(enrollment_id)['status'] == 'Active'
        assert repo.grade.programs()[0]['required_graduation_credits'] == original_credits

    submit(admin, f'/admin/grades/{enrollment_id}', {
        'student_id': '1', 'semester_id': '1', 'grade': 'A'
    }, 'Official grade saved.')

    with application.app_context():
        assert repositories().grade.enrollment_for_grading(enrollment_id)['status'] == 'Completed'


@pytest.mark.parametrize('invalid_id', ['abc', '0', '9223372036854775808'])
def test_grade_filter_rejects_malformed_ids(application, invalid_id):
    admin = sign_in(application, role='admin')
    assert admin.get('/admin/grades', query_string={'student_id': invalid_id}).status_code == 400


def test_plan_errors_and_forecast_ownership(application):
    student = sign_in(application)
    other = sign_in(application, second=True)

    response = submit(student, '/student/planner/', {
        'semester_id': '1', 'section_ids': ['1', '4']
    }, 'Draft saved successfully.')
    plan_id = int(parse_qs(urlsplit(response.request.url).query)['plan_id'][0])

    response = student.post('/student/planner/', data={
        'csrf': csrf(student), 'plan_id': plan_id, 'section_ids': ['9999']
    })
    assert response.status_code == 200
    assert b'no longer available' in response.data

    assert b'Select two different saved drafts' in student.get(
        f'/student/planner/compare?first={plan_id}&second={plan_id}'
    ).data
    # Without an explicit plan_id the forecast defaults to the newest saved draft.
    forecast = student.get('/student/gpa-prediction')
    assert forecast.status_code == 200
    assert b'Introduction to Programming' in forecast.data
    assert b'Linear Algebra' in forecast.data
    assert other.get(f'/student/gpa-prediction?plan_id={plan_id}').status_code == 404
    assert student.get('/student/gpa-prediction?plan_id=0').status_code == 400
    assert student.post('/student/gpa-prediction', data={'csrf': csrf(student)}).status_code == 400

    with application.app_context():
        assert set(repositories().plan.selected_sections(plan_id)) == {1, 4}


def test_invalid_role_login_and_missing_favorite(application):
    client = application.test_client()
    client.get('/login')
    response = client.post('/login', data={
        'csrf': csrf(client), 'email': 'student@example.com',
        'password': 'Student123', 'role': 'superuser'
    })
    assert b'Invalid email or password.' in response.data
    assert client.get('/student/dashboard').status_code == 302

    student = sign_in(application)
    assert student.get('/courses?selected=3').status_code == 200
    submit(student, '/student/favorites/9999/add', message='Course not found.')

    with application.app_context():
        assert not repositories().favorite.list_for_student(1)


def test_admin_cannot_move_waitlisted_section(application):
    student = sign_in(application)
    other = sign_in(application, second=True)
    admin = sign_in(application, role='admin')

    submit(other, '/registration/3', message='Registration successful.')
    submit(student, '/student/waitlist/3/join', message='You joined the waitlist.')
    fields = {
        'id': '3', 'course_id': '4', 'semester_id': '1',
        'section_number': '1', 'capacity': '1', 'day': 'Sunday',
        'start_time': '09:30', 'end_time': '11:00'
    }
    submit(admin, '/admin/manage/sections', fields, 'Cannot move a section')

    with application.app_context():
        repo = repositories()
        assert repo.admin.section_by_id(3)['course_id'] == 3
        assert repo.waitlist.entries_for_student(1)[0]['section_id'] == 3
