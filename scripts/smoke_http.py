"""Verify the running server over HTTP, including login and PDF export."""
import re
import sys
import time
from http.cookiejar import CookieJar
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPCookieProcessor


def run(base_url):
    opener = build_opener(HTTPCookieProcessor(CookieJar()))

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
        'email': 'student@example.com',
        'password': 'Student123',
        'role': 'student',
        'csrf': token.group(1)
    }).encode('utf-8')

    with opener.open(base_url + '/login', credentials, timeout=10) as response:
        assert response.geturl().endswith('/student/dashboard')
        assert response.status == 200

    for path in (
        '/courses',
        '/registration',
        '/student/progress',
        '/student/recommendations',
        '/student/timetable'
    ):
        with opener.open(base_url + path, timeout=10) as response:
            assert response.status == 200
            print('PASS', path)

    with opener.open(base_url + '/student/timetable.pdf', timeout=10) as response:
        assert response.headers.get_content_type() == 'application/pdf'
        assert response.read(5) == b'%PDF-'

    print('PASS PDF export')
    print('HTTP smoke test passed.')


if __name__ == '__main__':
    run(sys.argv[1].rstrip('/') if len(sys.argv) > 1 else 'http://127.0.0.1:5000')
