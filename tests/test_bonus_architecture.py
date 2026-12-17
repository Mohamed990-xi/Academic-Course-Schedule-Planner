"""Focused tests for the bonus architecture and dependency boundaries."""
from io import BytesIO
from unittest.mock import MagicMock, Mock

import pytest

from app import create_app
from app.adapters import pdf_adapter
from app.adapters.pdf_adapter import ReportLabPdfAdapter
from app.repositories.base import UnitOfWork
from app.repositories.factory import RepositoryFactory, repositories
from app.services import academic_service, registration_service
from app.services.transcript_pdf import transcript_pdf
from app.services.timetable_service import timetable_pdf
from app.strategies.credit_limit import (
    ExtendedCreditLimit,
    StandardCreditLimit,
    select_credit_limit,
)


# Pure unit tests: no database, HTTP client or Flask application required.

def test_standard_strategy_without_gpa():
    policy = select_credit_limit(None)

    assert isinstance(policy, StandardCreditLimit)
    assert policy.maximum_credits() == 13


def test_standard_strategy_below_threshold():
    assert select_credit_limit(1.99).maximum_credits() == 13


def test_extended_strategy_at_threshold():
    policy = select_credit_limit(2.0)

    assert isinstance(policy, ExtendedCreditLimit)
    assert policy.maximum_credits() == 20


def test_extended_strategy_above_threshold():
    assert select_credit_limit(3.9).maximum_credits() == 20


def test_factory_resolves_connection_lazily():
    connection = MagicMock()
    provider = Mock(return_value=connection)
    factory = RepositoryFactory(provider)

    provider.assert_not_called()
    factory.course.search_courses('CSAI')

    provider.assert_called_once_with()
    connection.execute.assert_called_once()


def test_repository_parameterizes_search():
    connection = MagicMock()
    factory = RepositoryFactory(lambda: connection)
    search = "' OR 1=1 --"

    factory.course.search_courses(search, '3', 'credits')

    query, parameters = connection.execute.call_args.args

    assert search not in query
    assert parameters == [f'%{search}%', f'%{search}%', 3]


def test_unit_of_work_commits_success():
    connection = Mock()
    unit = UnitOfWork(lambda: connection)

    with unit.transaction():
        connection.execute('operation')

    connection.execute.assert_any_call('BEGIN IMMEDIATE')
    connection.commit.assert_called_once_with()
    connection.rollback.assert_not_called()


def test_unit_of_work_rolls_back_on_failure():
    connection = Mock()
    unit = UnitOfWork(lambda: connection)

    with pytest.raises(ValueError):
        with unit.transaction():
            raise ValueError('Rejected')

    connection.rollback.assert_called_once_with()
    connection.commit.assert_not_called()


def test_registration_service_uses_repository(monkeypatch):
    factory = MagicMock()
    section = {'section_id': 4}
    factory.enrollment.section_for_registration.return_value = section
    factory.enrollment.reserve_seat.return_value = 1

    monkeypatch.setattr(registration_service, 'repositories', lambda: factory)
    validator = Mock(return_value=[])
    monkeypatch.setattr(registration_service, 'validate', validator)

    assert registration_service.register(7, 4) == []

    validator.assert_called_once_with(7, section)
    factory.enrollment.reserve_seat.assert_called_once_with(4)
    factory.enrollment.create_enrollment.assert_called_once_with(7, 4)
    factory.unit_of_work.transaction.assert_called_once_with()


def test_registration_rejects_invalid_without_reserving_seat(monkeypatch):
    factory = MagicMock()
    factory.enrollment.section_for_registration.return_value = {'section_id': 4}
    monkeypatch.setattr(registration_service, 'repositories', lambda: factory)
    monkeypatch.setattr(
        registration_service, 'validate',
        Mock(return_value=['Section is full.'])
    )

    assert registration_service.register(7, 4) == ['Section is full.']

    factory.enrollment.reserve_seat.assert_not_called()
    factory.enrollment.create_enrollment.assert_not_called()


def test_recommendations_with_mock_repositories(monkeypatch):
    factory = MagicMock()
    factory.academic.completed_attempts.return_value = [
        {'course_id': 1, 'grade': 'A', 'credit_hours': 3}
    ]
    factory.academic.course_requirements.return_value = (
        [{'course_id': 1}, {'course_id': 2}, {'course_id': 3}],
        {1: [], 2: [{'prerequisite_id': 1}], 3: [{'prerequisite_id': 99}]}
    )
    monkeypatch.setattr(academic_service, 'repositories', lambda: factory)

    result = academic_service.recommended_courses(9)

    assert [item['course']['course_id'] for item in result] == [2]


def test_pdf_adapter_delegates_timetable(monkeypatch):
    data = {'semester': 'Fall'}
    output = BytesIO(b'%PDF-demo')
    renderer = Mock(return_value=output)
    monkeypatch.setattr(pdf_adapter, 'render_timetable', renderer)

    assert ReportLabPdfAdapter().export_timetable(data) is output

    renderer.assert_called_once_with(data)


def test_pdf_adapter_delegates_transcript(monkeypatch):
    data = {'student': 'Demo'}
    output = BytesIO(b'%PDF-demo')
    renderer = Mock(return_value=output)
    monkeypatch.setattr(pdf_adapter, 'render_transcript', renderer)

    assert ReportLabPdfAdapter().export_transcript(data) is output

    renderer.assert_called_once_with(data)


# Factory/integration checks for isolated application instances.

def test_testing_profiles_have_distinct_database_paths():
    first = create_app('testing')
    second = create_app('testing')

    assert first.testing and second.testing
    assert first.config['DATABASE'] != second.config['DATABASE']
    assert first.extensions['repositories'] is not second.extensions['repositories']


def test_production_requires_secret(monkeypatch):
    monkeypatch.delenv('SECRET_KEY', raising=False)

    with pytest.raises(RuntimeError, match='SECRET_KEY'):
        create_app('production')


def test_production_disables_debug(tmp_path):
    app = create_app('production', {
        'SECRET_KEY': 'test-only-secret',
        'DATABASE': tmp_path / 'production.db'
    })

    assert not app.debug
    assert not app.testing


def test_factory_preserves_ten_blueprints():
    app = create_app('testing')

    assert set(app.blueprints) == {
        'auth', 'course', 'registration', 'admin', 'plan', 'academic',
        'timetable', 'grades', 'reviews', 'records'
    }


def test_factory_accepts_mock_dependencies():
    factory = Mock()
    exporter = Mock()
    exporter.export_transcript.return_value = BytesIO(b'%PDF-transcript')
    exporter.export_timetable.return_value = BytesIO(b'%PDF-timetable')

    app = create_app(
        'testing', repository_factory=factory, pdf_exporter=exporter
    )

    with app.app_context():
        assert repositories() is factory
        assert transcript_pdf({'student': 'Demo'}).read() == b'%PDF-transcript'
        assert timetable_pdf({'semester': 'Fall'}).read() == b'%PDF-timetable'

    exporter.export_transcript.assert_called_once_with({'student': 'Demo'})
    exporter.export_timetable.assert_called_once_with({'semester': 'Fall'})


def test_unit_of_work_translates_integrity_error():
    from sqlite3 import IntegrityError
    from app.repositories.errors import StorageConflict

    connection = Mock()
    unit = UnitOfWork(lambda: connection)

    with pytest.raises(StorageConflict):
        with unit.transaction():
            raise IntegrityError('duplicate key')

    connection.rollback.assert_called_once_with()
    connection.commit.assert_not_called()
