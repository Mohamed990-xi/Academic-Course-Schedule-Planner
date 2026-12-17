"""Construct repositories with a shared, lazy connection provider."""
from flask import current_app
from app.db import get_db
from app.repositories.base import UnitOfWork
from app.repositories.academic_repository import AcademicRepository
from app.repositories.admin_repository import AdminRepository
from app.repositories.course_repository import CourseRepository
from app.repositories.enrollment_repository import EnrollmentRepository
from app.repositories.forecast_repository import ForecastRepository
from app.repositories.grade_repository import GradeRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.review_repository import ReviewRepository
from app.repositories.section_repository import SectionRepository
from app.repositories.timetable_repository import TimetableRepository
from app.repositories.user_repository import UserRepository
from app.repositories.favorite_repository import FavoriteRepository
from app.repositories.waitlist_repository import WaitlistRepository
from app.repositories.notification_repository import NotificationRepository
from app.repositories.report_repository import ReportRepository


class RepositoryFactory:
    """Create domain repositories that participate in the same unit of work."""

    def __init__(self, connection_provider=get_db):
        self.academic = AcademicRepository(connection_provider)
        self.admin = AdminRepository(connection_provider)
        self.course = CourseRepository(connection_provider)
        self.enrollment = EnrollmentRepository(connection_provider)
        self.grade = GradeRepository(connection_provider)
        self.plan = PlanRepository(connection_provider)
        self.forecast = ForecastRepository(connection_provider, self.plan)
        self.review = ReviewRepository(connection_provider)
        self.section = SectionRepository(connection_provider)
        self.timetable = TimetableRepository(connection_provider)
        self.user = UserRepository(connection_provider)
        self.favorite = FavoriteRepository(connection_provider)
        self.waitlist = WaitlistRepository(connection_provider)
        self.notification = NotificationRepository(connection_provider)
        self.report = ReportRepository(connection_provider)
        self.unit_of_work = UnitOfWork(connection_provider)


def repositories():
    """Return the factory registered on the current Flask app."""
    return current_app.extensions['repositories']
