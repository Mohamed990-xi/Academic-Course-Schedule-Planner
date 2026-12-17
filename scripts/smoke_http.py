"""Verify the running server over HTTP using its demonstration accounts."""
import re
import sys
import time
from http.cookiejar import CookieJar
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor


def login(base_url, role, email, password, dashboard):
    opener = build_opener(HTTPCookieProcessor(CookieJar()))

    # The container may briefly reset connections as the server starts.
    for attempt in range(30):
        try:
            with opener.open(base_url + '/login', timeout=3) as response:
                html = response.read().decode('utf-8')
            break
        except (URLError, TimeoutError, ConnectionError):
            if attempt == 29:
                raise
            time.sleep(1)

    token = re.search(r'name="csrf"\s+value="([^"]+)"', html)
    assert token is not None, 'Login form did not contain a CSRF token.'

    credentials = urlencode({
        'email': email,
        'password': password,
        'role': role,
        'csrf': token.group(1)
    }).encode('utf-8')

    with opener.open(base_url + '/login', credentials, timeout=10) as response:
        assert response.geturl().endswith(dashboard)
        assert response.status == 200

    return opener


def check_pages(opener, base_url, paths):
    for path in paths:
        with opener.open(base_url + path, timeout=10) as response:
            assert response.status == 200
            assert response.geturl().endswith(path), f'Unexpected redirect for {path}'
            print('PASS', path)


def run(base_url):
    student = login(
        base_url,
        'student',
        'student@example.com',
        'Student123',
        '/student/dashboard'
    )

    check_pages(student, base_url, (
        '/courses',
        '/registration',
        '/student/progress',
        '/student/recommendations',
        '/student/timetable',
        '/student/requests',
        '/student/gpa-prediction',
        '/student/transcript',
        '/student/favorites',
        '/student/planner/compare',
        '/student/waitlist',
        '/student/notifications'
    ))

    with student.open(base_url + '/student/timetable.pdf', timeout=10) as response:
        assert response.headers.get_content_type() == 'application/pdf'
        assert response.read(5) == b'%PDF-'

    print('PASS PDF export')

    with student.open(base_url + '/student/transcript.pdf', timeout=10) as response:
        assert response.headers.get_content_type() == 'application/pdf'
        assert response.read(5) == b'%PDF-'

    print('PASS transcript PDF export')

    admin = login(
        base_url,
        'admin',
        'admin@example.com',
        'Admin123',
        '/admin/dashboard'
    )

    check_pages(admin, base_url, (
        '/admin/grades',
        '/admin/graduation',
        '/admin/requests',
        '/admin/enrollment-report'
    ))

    with admin.open(base_url + '/admin/enrollment-report.csv', timeout=10) as response:
        assert response.headers.get_content_type() == 'text/csv'
        assert response.read().decode('utf-8-sig').startswith('course_code,course_name,')

    print('PASS enrollment report CSV export')
    print('HTTP smoke test passed.')


if __name__ == '__main__':
    url = sys.argv[1].rstrip('/') if len(sys.argv) > 1 else 'http://127.0.0.1:5000'
    run(url)
