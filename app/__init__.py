"""Application Factory: configure and assemble independent Flask apps."""
import os
import secrets
from collections.abc import Mapping
from pathlib import Path
from tempfile import TemporaryDirectory

from flask import Flask, abort, redirect, request, session, url_for

from config import CONFIGURATIONS
from app.db import init_app
from app.controllers import register_blueprints
from app.repositories.factory import RepositoryFactory
from app.adapters.pdf_adapter import ReportLabPdfAdapter


def create_app(config_name=None, test_config=None, *, repository_factory=None, pdf_exporter=None):
    """Create a configured app with injectable persistence and PDF dependencies.

    Existing create_app({...}) calls are supported for the Phase 5 test suite.
    """
    if isinstance(config_name, Mapping):
        if test_config is not None:
            raise TypeError('Provide configuration overrides only once.')
        test_config = dict(config_name)
        config_name = None

    overrides = dict(test_config or {})

    if config_name is None:
        config_name = (
            'testing' if overrides.get('TESTING')
            else os.getenv('APP_CONFIG', 'development')
        )

    if config_name not in CONFIGURATIONS:
        raise ValueError(f'Unknown configuration profile: {config_name}')

    app = Flask(__name__)
    profile = CONFIGURATIONS[config_name]
    app.config.from_object(profile)
    app.config.update(profile.environment_overrides())
    app.config.update(overrides)
    app.config['CONFIG_NAME'] = config_name

    if app.testing:
        # Each testing app gets its own disposable file unless explicitly provided.
        if 'DATABASE' not in overrides:
            directory = TemporaryDirectory(prefix='academic-tests-')
            app.extensions['test_database_directory'] = directory
            app.config['DATABASE'] = Path(directory.name) / 'test.db'
        if 'SESSION_COOKIE_SECURE' not in overrides:
            app.config['SESSION_COOKIE_SECURE'] = False

    if config_name == 'production' and not app.secret_key:
        raise RuntimeError('Set SECRET_KEY before starting production.')

    if not app.secret_key:
        app.secret_key = secrets.token_hex(32)

    Path(app.config['DATABASE']).parent.mkdir(parents=True, exist_ok=True)

    init_app(app)
    app.extensions['repositories'] = (
        repository_factory if repository_factory is not None
        else RepositoryFactory()
    )
    app.extensions['pdf_exporter'] = (
        pdf_exporter if pdf_exporter is not None
        else ReportLabPdfAdapter()
    )

    register_blueprints(app)
    register_request_hooks(app)
    return app


def register_request_hooks(app):
    @app.before_request
    def csrf():
        if 'csrf' not in session:
            session['csrf'] = secrets.token_hex(32)

        if request.method == 'POST' and not secrets.compare_digest(
            request.form.get('csrf', ''), session['csrf']
        ):
            abort(400)

    @app.get('/')
    def index():
        return redirect(url_for('auth.login'))
