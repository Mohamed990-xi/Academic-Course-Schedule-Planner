import pytest
import sqlite3

from app import create_app
from app.db import get_db
from database.seed import seed
from app.services.admin_service import change, prerequisite, delete


# Create a separate application and database for testing
@pytest.fixture
def app(tmp_path):
    a = create_app({
        'TESTING': True,
        'DATABASE': tmp_path / 'admin.db',
        'SECRET_KEY': 'test-only'
    })

    with a.app_context():
        seed()

    return a


# Test administrator pages and access permissions
def test_admin_pages(app):
    c = app.test_client()

    with c.session_transaction() as s:
        s.update(user_id=1, role='admin', name='Demo')

    # Make sure all administrator pages are accessible
    for path in [
        '/admin/dashboard',
        '/admin/manage/courses',
        '/admin/manage/sections',
        '/admin/manage/periods',
        '/admin/prerequisites'
    ]:
        assert c.get(path).status_code == 200

    with c.session_transaction() as s:
        token = s['csrf']

    # Test adding a new course
    assert c.post(
        '/admin/manage/courses',
        data={
            'csrf': token,
            'course_code': 'NEW101',
            'course_name': 'New course',
            'credit_hours': '3'
        }
    ).status_code == 302

    assert b'NEW101' in c.get('/admin/manage/courses').data

    # Make sure students cannot access administrator pages
    with c.session_transaction() as s:
        s['role'] = 'student'

    assert c.get('/admin/manage/courses').status_code == 403


# Test course validation and database constraints
def test_course_constraints(app):
    with app.app_context():

        # Duplicate course codes should be rejected
        with pytest.raises(sqlite3.IntegrityError):
            change('courses', dict(
                course_code='CSAI101',
                course_name='Duplicate',
                credit_hours='3'
            ))

        # Courses referenced by other records cannot be deleted
        with pytest.raises(sqlite3.IntegrityError):
            delete('courses', 1)

        # Credit hours must be positive
        with pytest.raises(ValueError):
            change('courses', dict(
                course_code='NEW',
                course_name='New',
                credit_hours='0'
            ))


# Test circular and self-referencing prerequisites
def test_cycle(app):
    with app.app_context():

        with pytest.raises(ValueError):
            prerequisite(1, 2)

        with pytest.raises(ValueError):
            prerequisite(1, 1)


# Test section capacity and registration period validation
def test_capacity_and_period(app):
    with app.app_context():
        db = get_db()

        db.execute(
            'UPDATE Sections SET enrolled_count=2 WHERE section_id=1'
        )

        db.commit()

        # Capacity cannot be lower than the existing enrollment count
        with pytest.raises(ValueError):
            change('sections', dict(
                course_id='1',
                semester_id='1',
                section_number='1',
                capacity='1',
                day='Sunday',
                start_time='09:00',
                end_time='10:30'
            ), 1)

        # The registration period must end after its start date
        with pytest.raises(ValueError):
            change('periods', dict(
                semester_id='1',
                start_datetime='2026-12-10T10:00',
                end_datetime='2026-12-09T10:00'
            ), 1)