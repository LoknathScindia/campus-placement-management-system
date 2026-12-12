from sqlalchemy import select

from ..extensions import db
from ..models import Application, Drive, Recruiter, StudentProfile


class PlacementRepository:
    """Small query boundary used by services; authorization stays in services."""

    @staticmethod
    def student_for_user(user_id):
        return db.session.scalar(select(StudentProfile).where(StudentProfile.user_id == user_id))

    @staticmethod
    def recruiter_for_user(user_id):
        return db.session.scalar(select(Recruiter).where(Recruiter.user_id == user_id))

    @staticmethod
    def drive_for_update(drive_id):
        return db.session.scalar(select(Drive).where(Drive.drive_id == drive_id).with_for_update())

    @staticmethod
    def application_for_update(application_id):
        return db.session.scalar(select(Application).where(Application.application_id == application_id).with_for_update())
