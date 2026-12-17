"""Register domain Blueprints centrally; route definitions remain modular."""


def register_blueprints(app):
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

    blueprints = (
        auth_bp, course_bp, registration_bp, admin_bp, plan_bp,
        academic_bp, timetable_bp, grades_bp, reviews_bp, records_bp
    )

    for blueprint in blueprints:
        app.register_blueprint(blueprint)
