"""Optional fixtures for demonstrating the evolution features in a fresh test DB."""
from werkzeug.security import generate_password_hash

from app import create_app
from app.db import get_db
from app.repositories.factory import repositories
from app.services.plan_service import save_draft
from app.services.registration_service import register
from database.seed import seed


def prepare_demo():
    seed()
    db = get_db()

    with db:
        db.execute(
            """
            INSERT OR IGNORE INTO Students(name, email, password_hash, program_id)
            VALUES (?, ?, ?, 1)
            """,
            (
                'Waitlist Demo Student',
                'waitlist-demo@example.com',
                generate_password_hash('DemoWait123')
            )
        )

    student = db.execute(
        "SELECT student_id FROM Students WHERE email='student@example.com'"
    ).fetchone()['student_id']
    second_student = db.execute(
        "SELECT student_id FROM Students WHERE email='waitlist-demo@example.com'"
    ).fetchone()['student_id']

    repo = repositories()
    existing = []

    for draft in repo.plan.list_drafts(student):
        saved = repo.plan.get_draft(student, draft['plan_id'])

        if saved['semester_id'] == 1:
            existing.append(set(repo.plan.selected_sections(draft['plan_id'])))

    for selection in ([1, 3], [4]):
        if set(selection) not in existing:
            save_draft(student, 1, selection)

    section = repo.enrollment.section_for_registration(3)

    if section['enrolled_count'] < section['capacity']:
        errors = register(second_student, 3)

        if errors:
            print('Could not fill demo section: ' + '; '.join(errors))

    print('Demo drafts prepared. Use waitlist-demo@example.com / DemoWait123.')
    print('Inspect Calculus I (section ID 3) in registration.')


if __name__ == '__main__':
    with create_app().app_context():
        prepare_demo()
