import secrets
from pathlib import Path
from flask import Flask, session, request, abort, redirect, url_for
from config import Config
from app.db import init_app


# Create and configure the Flask application
def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    # Apply test configuration when provided
    if test_config:
        app.config.update(test_config)

    # Make sure the database directory exists
    Path(app.config['DATABASE']).parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Generate a secret key if one is not configured
    if not app.secret_key:
        app.secret_key = secrets.token_hex(32)

    init_app(app)

    # Import application blueprints
    from app.controllers.auth_controller import auth_bp
    from app.controllers.course_controller import course_bp
    from app.controllers.registration_controller import registration_bp
    from app.controllers.admin_controller import admin_bp

    from app.controllers.plan_controller import plan_bp
    from app.controllers.academic_controller import academic_bp
    from app.controllers.timetable_controller import timetable_bp
    from app.controllers.grade_controller import grades_bp
    from app.controllers.review_controller import reviews_bp
    from app.controllers.records_controller import records_bp

    # Register all application modules
    for bp in (
        auth_bp,
        course_bp,
        registration_bp,
        admin_bp,
        plan_bp,
        academic_bp,
        timetable_bp,
        grades_bp,
        reviews_bp,
        records_bp
    ):
        app.register_blueprint(bp)

    # Protect POST requests against CSRF attacks
    @app.before_request
    def csrf():
        if 'csrf' not in session:
            session['csrf'] = secrets.token_hex(32)

        if request.method == 'POST' and not secrets.compare_digest(
            request.form.get('csrf', ''),
            session['csrf']
        ):
            abort(400)

    # Redirect the home page to the login page
    @app.get('/')
    def index():
        return redirect(url_for('auth.login'))

    return app
