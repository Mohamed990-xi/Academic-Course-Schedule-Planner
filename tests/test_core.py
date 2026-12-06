import pytest

from app import create_app
from app.db import get_db
from database.seed import seed
from app.services.registration_service import register


# Set up a temporary application and database for testing
@pytest.fixture
def app(tmp_path):
    app = create_app({
        'TESTING': True,
        'DATABASE': tmp_path / 'test.db',
        'SECRET_KEY': 'test-only'
    })

    with app.app_context():
        seed()

    return app


# Test login and logout for both account types
@pytest.mark.parametrize(
    'role,email,password,path',
    [
        ('student', 'student@example.com', 'Student123', '/student/dashboard'),
        ('admin', 'admin@example.com', 'Admin123', '/admin/dashboard')
    ]
)
def test_login(app, role, email, password, path):
    c = app.test_client()
    c.get('/login')

    with c.session_transaction() as s:
        token = s['csrf']

    r = c.post('/login', data=dict(
        role=role,
        email=email,
        password=password,
        csrf=token
    ))

    # Check successful login and dashboard access
    assert r.location.endswith(path)
    assert c.get(path).status_code == 200

    # Check that users cannot access the other role's dashboard
    assert c.get(
        '/admin/dashboard' if role == 'student' else '/student/dashboard'
    ).status_code == 403

    with c.session_transaction() as s:
        token = s['csrf']

    # Check logout and restricted access after logout
    assert c.post('/logout', data={'csrf': token}).status_code == 302
    assert c.get(path).status_code == 302


# Test incorrect login credentials and missing CSRF tokens
def test_invalid(app):
    c = app.test_client()
    c.get('/login')

    with c.session_transaction() as s:
        token = s['csrf']

    assert b'Invalid email or password' in c.post(
        '/login',
        data=dict(
            role='student',
            email='student@example.com',
            password='wrong',
            csrf=token
        )
    ).data

    assert c.post('/login', data={}).status_code == 400


# Test course catalog search and filtering
def test_catalog(app):
    c = app.test_client()

    with c.session_transaction() as s:
        s.update(user_id=1, role='student', name='Demo')

    assert b'Calculus I' in c.get('/courses?q=MATH101&credits=4').data
    assert b'No matching courses' in c.get('/courses?q=nonexistent').data


# Test course registration and validation rules
def test_registration(app):
    with app.app_context():

        # Check missing prerequisites
        assert 'Missing prerequisite' in register(1, 2)[0]

        # Check successful registration
        assert register(1, 1) == []

        # Check duplicate registration and timetable conflicts
        assert 'Course already registered.' in register(1, 1)
        assert 'Timetable conflict.' in register(1, 3)

        # Verify the section enrollment count
        assert get_db().execute(
            'SELECT enrolled_count FROM Sections WHERE section_id=1'
        ).fetchone()[0] == 1

        # Verify that only one enrollment was created
        assert get_db().execute(
            'SELECT COUNT(*) FROM Enrollments'
        ).fetchone()[0] == 1


# Test registration outside the allowed period
def test_closed(app):
    with app.app_context():
        db = get_db()

        db.execute(
            "UPDATE AddDropPeriods "
            "SET start_datetime='2000-01-01', end_datetime='2000-01-02'"
        )

        db.commit()

        assert 'Registration period is closed.' in register(1, 4)