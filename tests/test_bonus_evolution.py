"""FR-21 through FR-25: isolated tests plus integrated HTTP and data checks."""
from datetime import datetime
import csv
from io import StringIO
from unittest.mock import MagicMock, Mock

import pytest

from app import create_app
from app.db import get_db
from app.repositories.factory import repositories
from app.services import favorite_service, waitlist_service
from app.services.comparison_service import conflicting_pairs, compare_plans, summarize
from app.services.grade_service import record_grade
from app.services.notification_service import notify_seat_open
from app.services.plan_service import save_draft
from app.services.registration_service import drop_enrollment, register
from app.services.report_service import csv_safe, enrollment_report, report_summary
from app.services.review_service import submit_request, decide_request
from app.services.admin_service import change
from database.seed import seed
from werkzeug.security import generate_password_hash


# Isolated unit tests.

def test_favorite_requires_existing_course(monkeypatch):
    repo = MagicMock()
    repo.favorite.course_exists.return_value = False
    monkeypatch.setattr(favorite_service, 'repositories', lambda: repo)

    with pytest.raises(ValueError, match='Course not found'):
        favorite_service.add_favorite(1, 999)

    repo.favorite.add.assert_not_called()


def test_favorite_add_uses_student_and_course(monkeypatch):
    repo = MagicMock()
    repo.favorite.course_exists.return_value = True
    repo.favorite.add.return_value = 1
    monkeypatch.setattr(favorite_service, 'repositories', lambda: repo)

    assert favorite_service.add_favorite(2, 5)
    repo.favorite.add.assert_called_once_with(2, 5)


def section(course_id, start, end, day='Sunday', credits=3):
    return {
        'course_id': course_id, 'course_code': f'C{course_id}',
        'credit_hours': credits, 'day': day,
        'start_time': start, 'end_time': end
    }


def test_comparison_detects_overlap_but_not_adjacent_time():
    rows = [
        section(1, '09:00', '10:00'),
        section(2, '10:00', '11:00'),
        section(3, '09:30', '10:00'),
        section(4, '09:00', '10:00', 'Monday')
    ]

    assert conflicting_pairs(rows) == [('C1', 'C3')]


def test_comparison_counts_unique_course_credits():
    rows = [section(1, '09:00', '10:00', credits=4), section(2, '10:00', '11:00')]
    result = summarize(rows)
    assert result['credits'] == 7
    assert result['course_count'] == 2


def test_comparison_rejects_identical_drafts():
    with pytest.raises(ValueError, match='different'):
        compare_plans(1, 4, 4)


def test_period_includes_boundaries():
    period = {'start_datetime': '2026-01-01T08:00:00', 'end_datetime': '2026-01-01T10:00:00'}

    assert waitlist_service.period_is_open(period, datetime(2026, 1, 1, 8))
    assert waitlist_service.period_is_open(period, datetime(2026, 1, 1, 10))
    assert not waitlist_service.period_is_open(period, datetime(2026, 1, 1, 11))
    assert not waitlist_service.period_is_open(None)


def test_waitlist_rejects_available_section(monkeypatch):
    repo = MagicMock()
    repo.enrollment.section_for_registration.return_value = {
        'semester_id': 1, 'course_id': 2, 'capacity': 20, 'enrolled_count': 10
    }
    repo.enrollment.registration_period.return_value = {
        'start_datetime': '2000-01-01T00:00:00',
        'end_datetime': '2100-01-01T00:00:00'
    }
    monkeypatch.setattr(waitlist_service, 'repositories', lambda: repo)

    with pytest.raises(ValueError, match='Seats are available'):
        waitlist_service.join_waitlist(1, 2)

    repo.waitlist.add.assert_not_called()


def test_seat_alert_only_when_full_to_open():
    repo = MagicMock()
    before = {'section_id': 3, 'capacity': 2, 'enrolled_count': 1}

    notify_seat_open(repo, before)

    repo.notification.create.assert_not_called()
    repo.enrollment.section_for_registration.assert_not_called()


def test_seat_alert_targets_waiting_students():
    repo = MagicMock()
    before = {'section_id': 3, 'capacity': 1, 'enrolled_count': 1}
    repo.enrollment.section_for_registration.return_value = {
        'semester_id': 1, 'capacity': 1, 'enrolled_count': 0
    }
    repo.enrollment.registration_period.return_value = {
        'start_datetime': '2000-01-01T00:00:00',
        'end_datetime': '2100-01-01T00:00:00'
    }
    repo.waitlist.section_label.return_value = {'course_code': 'MATH101', 'section_number': 1}
    repo.waitlist.students_for_section.return_value = [{'student_id': 7}, {'student_id': 9}]

    notify_seat_open(repo, before)

    calls = repo.notification.create.call_args_list
    assert [call.args[0] for call in calls] == [7, 9]
    assert all(call.args[1] == 'Seat available' for call in calls)


def test_report_aggregates_capacity_and_utilization():
    result = report_summary([
        {'capacity': 10, 'enrolled_count': 4, 'available': 6, 'waiting': 2},
        {'capacity': 20, 'enrolled_count': 11, 'available': 9, 'waiting': 0}
    ])
    assert result == {
        'sections': 2, 'capacity': 30, 'occupied': 15,
        'available': 15, 'waiting': 2, 'utilization': 50.0
    }


def test_report_empty_summary_and_csv_injection_protection():
    assert report_summary([])['utilization'] == 0
    assert csv_safe('=2+3') == "'=2+3"
    assert csv_safe('  +2') == "'  +2"
    assert csv_safe('CSAI203') == 'CSAI203'
    assert csv_safe(12) == 12


# Integration fixtures and workflow tests.

@pytest.fixture
def app(tmp_path):
    application = create_app('testing', {
        'DATABASE': tmp_path / 'evolution.db',
        'SECRET_KEY': 'test-only'
    })

    with application.app_context():
        seed()
        db = get_db()
        db.executemany(
            'INSERT INTO Students(student_id,name,email,password_hash,program_id) VALUES(?,?,?,?,1)',
            [
                (2, 'Second Student', 'second@example.com', generate_password_hash('Second123')),
                (3, 'Third Student', 'third@example.com', generate_password_hash('Third123'))
            ]
        )
        db.commit()

    return application


def client_for(app, student_id=1, role='student'):
    client = app.test_client()

    with client.session_transaction() as session:
        session.update(user_id=student_id, role=role, name='Demo')

    client.get('/')

    with client.session_transaction() as session:
        token = session['csrf']

    return client, token


def active_enrollment_id(student_id, section_id):
    return next(
        row['enrollment_id']
        for row in repositories().enrollment.active_sections(student_id)
        if row['section_id'] == section_id
    )


def test_favorites_unique_and_private(app):
    student, token = client_for(app, 1)
    other, other_token = client_for(app, 2)

    for _ in range(2):
        response = student.post('/student/favorites/1/add', data={'csrf': token})
        assert response.status_code == 302

    with app.app_context():
        assert len(repositories().favorite.list_for_student(1)) == 1
        assert len(repositories().favorite.list_for_student(2)) == 0

    assert b'Introduction to Programming' in student.get('/student/favorites').data
    assert b'Introduction to Programming' not in other.get('/student/favorites').data

    other.post('/student/favorites/1/remove', data={'csrf': other_token})
    assert b'Introduction to Programming' in student.get('/student/favorites').data

    student.post('/student/favorites/1/remove', data={'csrf': token})
    assert b'No saved courses yet' in student.get('/student/favorites').data


def test_plan_comparison_read_only_and_owned(app):
    with app.app_context():
        first = save_draft(1, 1, [1, 3])
        second = save_draft(1, 1, [4])
        foreign = save_draft(2, 1, [2])

        result = compare_plans(1, first, second)

        assert result['first']['credits'] == 7
        assert result['second']['credits'] == 3
        assert len(result['first']['conflicts']) == 1
        assert repositories().plan.selected_sections(first) == [1, 3]

    student, _ = client_for(app)
    response = student.get(f'/student/planner/compare?first={first}&second={second}')
    assert response.status_code == 200
    assert b'1 overlapping pair' in response.data
    assert student.get(f'/student/planner/compare?first={first}&second={foreign}').status_code == 404


def test_waitlist_positions_and_cancel_ownership(app):
    with app.app_context():
        assert register(2, 3) == []
        waitlist_service.join_waitlist(1, 3)
        waitlist_service.join_waitlist(3, 3)
        repo = repositories()

        assert repo.waitlist.entries_for_student(1)[0]['position'] == 1
        assert repo.waitlist.entries_for_student(3)[0]['position'] == 2

        with pytest.raises(ValueError, match='already'):
            waitlist_service.join_waitlist(1, 3)

        with pytest.raises(ValueError, match='not found'):
            waitlist_service.cancel_waitlist(2, 3)

        waitlist_service.cancel_waitlist(1, 3)

        assert repo.waitlist.entries_for_student(3)[0]['position'] == 1
        assert repo.enrollment.section_for_registration(3)['enrolled_count'] == 1


def test_drop_notifies_and_registration_removes_waitlist(app):
    with app.app_context():
        assert register(2, 3) == []
        seat_holder = active_enrollment_id(2, 3)
        waitlist_service.join_waitlist(1, 3)
        waitlist_service.join_waitlist(3, 3)

        assert drop_enrollment(2, seat_holder) == []
        repo = repositories()
        assert repo.notification.unread_count(1) == 1
        assert repo.notification.unread_count(3) == 1
        assert repo.notification.unread_count(2) == 0
        assert not repo.enrollment.active_sections(1)

        assert register(1, 3) == []
        assert not repo.waitlist.entries_for_student(1)
        assert len(repo.waitlist.entries_for_student(3)) == 1
        assert repo.enrollment.section_for_registration(3)['enrolled_count'] == 1


def test_grade_completion_opens_seat_and_notifies_once(app):
    with app.app_context():
        assert register(2, 3) == []
        enrollment = active_enrollment_id(2, 3)
        waitlist_service.join_waitlist(1, 3)

        record_grade(enrollment, 'A')
        repo = repositories()
        assert repo.notification.unread_count(1) == 1

        record_grade(enrollment, 'B')
        assert repo.notification.unread_count(1) == 1


def test_capacity_increase_alerts_waitlist(app):
    with app.app_context():
        assert register(2, 3) == []
        waitlist_service.join_waitlist(1, 3)

        form = {
            'course_id': '3', 'semester_id': '1', 'section_number': '1',
            'capacity': '2', 'day': 'Sunday',
            'start_time': '09:30', 'end_time': '11:00'
        }
        change('sections', form, 3)

        repo = repositories()
        assert repo.notification.unread_count(1) == 1
        assert repo.enrollment.section_for_registration(3)['capacity'] == 2


def test_review_alert_private_and_read_controls(app):
    with app.app_context():
        request_id = submit_request(1, 'Grade review', 'Please review the grade.')
        decide_request(request_id, 1, 'Approved', 'Reviewed.')

        with pytest.raises(ValueError):
            decide_request(request_id, 1, 'Rejected', 'Changed mind.')

        items = repositories().notification.list_for_student(1)
        assert len(items) == 1
        notification_id = items[0]['notification_id']

    student, token = client_for(app, 1)
    other, other_token = client_for(app, 2)

    assert b'<strong>Review decision</strong>' in student.get('/student/notifications').data
    assert b'<strong>Review decision</strong>' not in other.get('/student/notifications').data

    assert other.post(
        f'/student/notifications/{notification_id}/read', data={'csrf': other_token}
    ).status_code == 404

    assert student.post(
        f'/student/notifications/{notification_id}/read', data={'csrf': token}
    ).status_code == 302

    with app.app_context():
        assert repositories().notification.unread_count(1) == 0


def test_reports_admin_only_and_csv_filters(app):
    with app.app_context():
        assert register(2, 3) == []
        waitlist_service.join_waitlist(1, 3)
        rows, summary = enrollment_report(1, 3)
        assert len(rows) == 1
        assert summary['occupied'] == 1
        assert summary['waiting'] == 1
        assert rows[0]['active'] == 1

    admin, _ = client_for(app, 1, 'admin')
    student, _ = client_for(app, 1, 'student')

    page = admin.get('/admin/enrollment-report?course_id=3')
    assert page.status_code == 200
    assert b'Calculus I' in page.data
    assert student.get('/admin/enrollment-report').status_code == 403
    assert student.get('/admin/enrollment-report.csv').status_code == 403

    response = admin.get('/admin/enrollment-report.csv?semester_id=1&course_id=3')
    assert response.status_code == 200
    assert response.mimetype == 'text/csv'
    assert response.headers['Cache-Control'] == 'private, no-store'
    data = list(csv.DictReader(StringIO(response.data.decode('utf-8-sig'))))
    assert len(data) == 1
    assert data[0]['course_code'] == 'MATH101'
    assert data[0]['waiting'] == '1'


def test_new_routes_csrf_role_and_large_id(app):
    student, token = client_for(app)
    admin, admin_token = client_for(app, 1, 'admin')

    for path in (
        '/student/favorites', '/student/planner/compare',
        '/student/waitlist', '/student/notifications'
    ):
        assert student.get(path).status_code == 200
        assert admin.get(path).status_code == 403

    assert student.post('/student/favorites/1/add').status_code == 400
    assert student.post('/student/waitlist/3/join').status_code == 400
    assert student.post('/student/notifications/read-all').status_code == 400
    assert admin.post('/student/favorites/1/add', data={'csrf': admin_token}).status_code == 403
    assert student.post('/student/favorites/99999999999999999999999/add', data={'csrf': token}).status_code == 400
    assert admin.get('/admin/enrollment-report?semester_id=bad').status_code == 400


def test_additive_schema_initialization_keeps_old_rows(app):
    with app.app_context():
        db = get_db()
        for table in ('Notifications', 'SectionWaitlist', 'CourseFavorites'):
            db.execute(f'DROP TABLE {table}')
        db.commit()
        before = db.execute('SELECT COUNT(*) FROM Students').fetchone()[0]

    result = app.test_cli_runner().invoke(args=['init-db'])
    assert result.exit_code == 0

    with app.app_context():
        db = get_db()
        assert db.execute('SELECT COUNT(*) FROM Students').fetchone()[0] == before
        assert len(repositories().favorite.list_for_student(1)) == 0
        assert len(repositories().waitlist.entries_for_student(1)) == 0
