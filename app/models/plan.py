"""Compatibility functions; persistence lives in repositories."""
from app.repositories.factory import repositories


def list_semesters():
    return repositories().plan.list_semesters()


def list_drafts(student_id):
    return repositories().plan.list_drafts(student_id)


def list_sections(semester_id):
    return repositories().plan.list_sections(semester_id)


def get_draft(student_id, plan_id):
    return repositories().plan.get_draft(student_id, plan_id)


def selected_sections(plan_id):
    return repositories().plan.selected_sections(plan_id)
