"""Transactional draft planning independent of official registration."""
from app.repositories.factory import repositories


def save_draft(student_id, semester_id, section_ids, plan_id=None):
    try:
        semester_id = int(semester_id)
        section_ids = [int(value) for value in section_ids]
    except (TypeError, ValueError):
        raise ValueError('Invalid semester or section selection.') from None

    repo = repositories()

    with repo.unit_of_work.transaction():
        if not repo.plan.semester_exists(semester_id):
            raise ValueError('Semester does not exist.')

        if plan_id is not None:
            draft = repo.plan.get_draft(student_id, plan_id)

            if draft is None or draft['semester_id'] != semester_id:
                raise ValueError('Draft not found or semester cannot be changed.')

        courses = set()

        for section_id in section_ids:
            section = repo.plan.section_in_semester(section_id, semester_id)
            if section is None:
                raise ValueError('A selected section is no longer available in this semester.')
            if section['course_id'] in courses:
                raise ValueError('Select only one section per course.')
            courses.add(section['course_id'])

        if plan_id is None:
            plan_id = repo.plan.create_draft(student_id, semester_id)

        repo.plan.replace_items(plan_id, section_ids)

    return plan_id
