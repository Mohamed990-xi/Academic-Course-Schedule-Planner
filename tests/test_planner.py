import pytest

from app import create_app
from app.db import get_db
from app.services.plan_service import save_draft
from database.seed import seed


@pytest.fixture
def app(tmp_path):
    application = create_app({'TESTING': True, 'DATABASE': tmp_path / 'test.db',
                              'SECRET_KEY': 'test-only'})
    with application.app_context():
        seed()
    return application


def test_create_and_edit(app):
    with app.app_context():
        db = get_db()
        before = db.execute('SELECT SUM(enrolled_count) FROM Sections').fetchone()[0]
        plan_id = save_draft(1, 1, [1])
        assert save_draft(1, 1, [2], plan_id) == plan_id
        assert db.execute('SELECT section_id FROM PlanItems').fetchone()[0] == 2
        assert db.execute('SELECT COUNT(*) FROM SemesterPlans').fetchone()[0] == 1
        assert db.execute('SELECT COUNT(*) FROM Enrollments').fetchone()[0] == 0
        assert db.execute('SELECT SUM(enrolled_count) FROM Sections').fetchone()[0] == before


def test_invalid_edit_preserves_draft(app):
    with app.app_context():
        plan_id = save_draft(1, 1, [1])
        with pytest.raises(ValueError):
            save_draft(1, 1, [99999], plan_id)
        with pytest.raises(ValueError):
            save_draft(999, 1, [], plan_id)
        assert get_db().execute('SELECT section_id FROM PlanItems').fetchone()[0] == 1


def test_planner_route(app):
    client = app.test_client()
    with client.session_transaction() as session:
        session.update(user_id=1, role='student', name='Demo', csrf='test')
    response = client.post('/student/planner/', data={
        'csrf': 'test', 'semester_id': '1', 'section_ids': ['1']
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'Save changes' in response.data
    assert client.get('/student/planner/?plan_id=99999').status_code == 404
