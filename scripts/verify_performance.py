"""Measure 100 representative integrated actions using a temporary database.

This is an in-process HTTP benchmark, not a browser or network latency test.
"""
from collections import defaultdict
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from time import perf_counter

from app import create_app
from app.db import get_db
from app.models.enrollment import active_sections
from database.demo_progress import add_demo_history


def signed_in_client(app, email, password, role, dashboard):
    client = app.test_client()
    client.get('/login')

    with client.session_transaction() as session:
        token = session['csrf']

    response = client.post('/login', data={
        'email': email,
        'password': password,
        'role': role,
        'csrf': token
    })
    assert response.location.endswith(dashboard)

    client.get(dashboard)

    with client.session_transaction() as session:
        token = session['csrf']

    return client, token


def run():
    with TemporaryDirectory() as folder:
        app = create_app({
            'TESTING': True,
            'DATABASE': Path(folder) / 'performance.db',
            'SECRET_KEY': 'temporary-performance-test'
        })

        with app.app_context():
            add_demo_history()
            enrollment_id = get_db().execute(
                """
                SELECT enrollment_id FROM Enrollments
                WHERE student_id=1 AND status='Completed'
                ORDER BY enrollment_id LIMIT 1
                """
            ).fetchone()[0]

        student, student_csrf = signed_in_client(
            app, 'student@example.com', 'Student123', 'student', '/student/dashboard'
        )

        admin, admin_csrf = signed_in_client(
            app, 'admin@example.com', 'Admin123', 'admin', '/admin/dashboard'
        )

        samples = defaultdict(list)
        plan_id = None

        def measure(client, label, method, path, data=None, content=None):
            start = perf_counter()
            response = client.open(
                path, method=method, data=data, follow_redirects=True
            )
            elapsed = perf_counter() - start

            assert response.status_code == 200, (path, response.status_code)

            if content is not None:
                assert content in response.data, (path, 'Expected success evidence missing.')

            samples[label].append(elapsed)
            return response

        for _ in range(4):
            measure(student, 'Dashboard', 'GET', '/student/dashboard')
            measure(student, 'Catalog search', 'GET', '/courses?q=MATH')
            measure(student, 'Planner', 'GET', '/student/planner/')

            draft_data = {
                'csrf': student_csrf,
                'semester_id': '1',
                'section_ids': ['1', '4']
            }

            if plan_id is not None:
                draft_data['plan_id'] = str(plan_id)

            measure(student, 'Save draft', 'POST', '/student/planner/',
                    draft_data, b'Draft saved successfully')

            with app.app_context():
                plan_id = get_db().execute(
                    'SELECT MAX(plan_id) FROM SemesterPlans WHERE student_id=1'
                ).fetchone()[0]

            measure(student, 'Progress', 'GET', '/student/progress')
            measure(student, 'Recommendations', 'GET', '/student/recommendations')
            measure(student, 'Forecast view', 'GET', f'/student/gpa-prediction?plan_id={plan_id}')
            measure(student, 'Compare GPA scenarios', 'POST', '/student/gpa-prediction', {
                'csrf': student_csrf,
                'plan_id': str(plan_id),
                'a_1': 'A',
                'a_4': 'A',
                'b_1': 'B',
                'b_4': 'B'
            }, b'Prediction results')

            measure(student, 'Transcript', 'GET', '/student/transcript')
            measure(student, 'Transcript PDF', 'GET', '/student/transcript.pdf', content=b'%PDF-')
            measure(student, 'Registration page', 'GET', '/registration')
            measure(student, 'Register', 'POST', '/registration/4',
                    {'csrf': student_csrf}, b'Registration successful.')

            with app.app_context():
                active_id = active_sections(1)[0]['enrollment_id']

            measure(student, 'Timetable', 'GET', '/student/timetable')
            measure(student, 'Timetable PDF', 'GET', '/student/timetable.pdf', content=b'%PDF-')
            measure(student, 'Drop', 'POST', f'/registration/drop/{active_id}',
                    {'csrf': student_csrf}, b'Course dropped successfully.')

            with app.app_context():
                assert not active_sections(1)

            measure(student, 'Submit review', 'POST', '/student/requests', {
                'csrf': student_csrf,
                'request_type': 'Grade review',
                'reason': 'Performance test request'
            }, b'Your academic review request has been submitted.')

            measure(student, 'Student review list', 'GET', '/student/requests')

            with app.app_context():
                request_id = get_db().execute(
                    'SELECT MAX(request_id) FROM ReviewRequests WHERE student_id=1'
                ).fetchone()[0]

            measure(admin, 'Admin dashboard', 'GET', '/admin/dashboard')
            measure(admin, 'Grade management', 'GET', '/admin/grades')
            measure(admin, 'Grade correction', 'POST', f'/admin/grades/{enrollment_id}',
                    {'csrf': admin_csrf, 'grade': 'A'}, b'Official grade saved')
            measure(admin, 'Review queue', 'GET', '/admin/requests')
            measure(admin, 'Review decision', 'POST', f'/admin/requests/{request_id}/decision', {
                'csrf': admin_csrf,
                'decision': 'Approved',
                'comment': 'Performance test response.'
            }, b'Request decision saved.')

            measure(admin, 'Graduation settings', 'GET', '/admin/graduation')
            measure(admin, 'Graduation update', 'POST', '/admin/graduation/1',
                    {'csrf': admin_csrf, 'credits': '140'}, b'Graduation requirement saved.')
            measure(admin, 'Course management', 'GET', '/admin/manage/courses')

        values = []

        for label, times in samples.items():
            values.extend(times)
            print(f'{label:24} mean={mean(times):.4f}s max={max(times):.4f}s')

        assert len(values) == 100
        within_limit = sum(value <= 3 for value in values)

        print(f'Actions within 3 seconds: {within_limit}/{len(values)}')
        print('PASS' if within_limit >= 95 else 'FAIL')
        print('Scope: in-process HTTP requests, not browser rendering or network time.')

        if within_limit < 95:
            raise SystemExit(1)


if __name__ == '__main__':
    run()
