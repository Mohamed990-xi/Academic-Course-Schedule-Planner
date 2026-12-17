"""Compatibility functions; persistence lives in repositories."""
from app.repositories.factory import repositories


def forecast_draft(student_id, plan_id):
    return repositories().forecast.forecast_draft(student_id, plan_id)
