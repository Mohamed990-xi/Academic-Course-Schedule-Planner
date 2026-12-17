"""Measure 100 representative actions against a fresh, temporary database."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from collections import defaultdict
from statistics import mean

from app import create_app
from app.models.enrollment import active_sections
from database.seed import seed


def run():
    with TemporaryDirectory() as folder:
        app = create_app({
            'TESTING': True,
            'DATABASE': Path(folder) / 'performance.db',
            'SECRET_KEY': 'temporary-performance-test'
        })

        with app.app_context():
            seed()

        client = app.test_client()
        client.get('/login')

        with client.session_transaction() as session:
            token = session['csrf']

        response = client.post('/login', data={
            'email': 'student@example.com',
            'password': 'Student123',
            'role': 'student',
            'csrf': token
        })
        assert response.location.endswith('/student/dashboard')

        client.get('/student/dashboard')

        with client.session_transaction() as session:
            token = session['csrf']

        samples = defaultdict(list)

        def measure(label, method, path, expected=200, data=None):
            start = perf_counter()
            response = client.open(path, method=method, data=data)
            elapsed = perf_counter() - start

            assert response.status_code == expected, (path, response.status_code)
            samples[label].append(elapsed)

        for _ in range(10):
            measure('Dashboard', 'GET', '/student/dashboard')
            measure('Catalog search', 'GET', '/courses?q=MATH')
            measure('Planner', 'GET', '/student/planner/')
            measure('Progress', 'GET', '/student/progress')
            measure('Recommendations', 'GET', '/student/recommendations')
            measure('Timetable', 'GET', '/student/timetable')
            measure('PDF export', 'GET', '/student/timetable.pdf')
            measure('Registration page', 'GET', '/registration')
            measure('Register', 'POST', '/registration/1', 302, {'csrf': token})

            with app.app_context():
                enrollment_id = active_sections(1)[0]['enrollment_id']

            measure('Drop', 'POST', f'/registration/drop/{enrollment_id}',
                    302, {'csrf': token})

            with app.app_context():
                assert not active_sections(1)

        values = []
        for label, times in samples.items():
            values.extend(times)
            print(f'{label:20} mean={mean(times):.4f}s max={max(times):.4f}s')

        within_limit = sum(value <= 3 for value in values)
        print(f'Actions within 3 seconds: {within_limit}/{len(values)}')
        print('PASS' if within_limit >= 95 else 'FAIL')
        print('Scope: in-process HTTP requests, not browser rendering or network time.')

        if within_limit < 95:
            raise SystemExit(1)


if __name__ == '__main__':
    run()
