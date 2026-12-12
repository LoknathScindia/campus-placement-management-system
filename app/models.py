from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum

from flask_login import UserMixin
from sqlalchemy import CheckConstraint, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import validates

from .extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class UserRole(str, Enum):
    STUDENT = "STUDENT"
    OFFICER = "OFFICER"
    RECRUITER = "RECRUITER"


class DriveStatus(str, Enum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    CLOSED = "CLOSED"


class ApplicationStatus(str, Enum):
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    SELECTED = "SELECTED"
    REJECTED = "REJECTED"


class ResultStatus(str, Enum):
    SELECTED = "SELECTED"
    REJECTED = "REJECTED"


class TimestampMixin:
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class User(UserMixin, TimestampMixin, db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(160), nullable=False)
    role = db.Column(db.Enum(UserRole, name="user_role"), nullable=False, index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    @property
    def id(self):
        return self.user_id

    student_profile = db.relationship("StudentProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    recruiter_profile = db.relationship("Recruiter", back_populates="user", uselist=False, cascade="all, delete-orphan")


class StudentProfile(TimestampMixin, db.Model):
    __tablename__ = "student_profiles"
    __table_args__ = (
        CheckConstraint("cgpa >= 0 AND cgpa <= 10", name="ck_student_cgpa_range"),
        CheckConstraint("backlogs >= 0", name="ck_student_backlogs_nonnegative"),
        Index("ix_student_profiles_branch_verified", "branch", "verified"),
    )

    student_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, unique=True)
    usn = db.Column(db.String(32), nullable=False, unique=True, index=True)
    branch = db.Column(db.String(32), nullable=False)
    cgpa = db.Column(db.Numeric(4, 2), nullable=False)
    backlogs = db.Column(db.Integer, nullable=False, default=0)
    phone = db.Column(db.String(25), nullable=True)
    verified = db.Column(db.Boolean, nullable=False, default=False)
    verified_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=True)
    verified_at = db.Column(db.DateTime(timezone=True), nullable=True)

    user = db.relationship("User", foreign_keys=[user_id], back_populates="student_profile")
    verifier = db.relationship("User", foreign_keys=[verified_by])
    applications = db.relationship("Application", back_populates="student", cascade="all, delete-orphan")

    @validates("cgpa")
    def validate_cgpa(self, _key, value):
        decimal = Decimal(value)
        if not Decimal("0") <= decimal <= Decimal("10"):
            raise ValueError("CGPA must be between 0 and 10.")
        return decimal

    @validates("backlogs")
    def validate_backlogs(self, _key, value):
        if int(value) < 0:
            raise ValueError("Active backlogs cannot be negative.")
        return int(value)

    @property
    def is_complete(self):
        return bool(self.usn and self.branch and self.cgpa is not None and self.backlogs is not None)


class Recruiter(TimestampMixin, db.Model):
    __tablename__ = "recruiters"

    recruiter_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, unique=True)
    company = db.Column(db.String(160), nullable=False)

    user = db.relationship("User", back_populates="recruiter_profile")
    drives = db.relationship("Drive", back_populates="recruiter")


class Drive(TimestampMixin, db.Model):
    __tablename__ = "drives"
    __table_args__ = (
        CheckConstraint("minimum_cgpa >= 0 AND minimum_cgpa <= 10", name="ck_drive_minimum_cgpa_range"),
        CheckConstraint("maximum_backlogs >= 0", name="ck_drive_max_backlogs_nonnegative"),
        Index("ix_drives_status_deadline", "status", "deadline"),
    )

    drive_id = db.Column(db.Integer, primary_key=True)
    recruiter_id = db.Column(db.Integer, db.ForeignKey("recruiters.recruiter_id"), nullable=True, index=True)
    company_name = db.Column(db.String(160), nullable=False)
    job_title = db.Column(db.String(160), nullable=False)
    job_description = db.Column(db.Text, nullable=False)
    minimum_cgpa = db.Column(db.Numeric(4, 2), nullable=False)
    eligible_branches = db.Column(ARRAY(db.String(32)), nullable=False)
    maximum_backlogs = db.Column(db.Integer, nullable=False, default=0)
    deadline = db.Column(db.DateTime(timezone=True), nullable=False)
    status = db.Column(db.Enum(DriveStatus, name="drive_status"), nullable=False, default=DriveStatus.DRAFT)
    created_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    published_at = db.Column(db.DateTime(timezone=True), nullable=True)

    recruiter = db.relationship("Recruiter", back_populates="drives")
    creator = db.relationship("User", foreign_keys=[created_by])
    applications = db.relationship("Application", back_populates="drive", cascade="all, delete-orphan")
    schedules = db.relationship("Schedule", back_populates="drive", cascade="all, delete-orphan", order_by="Schedule.date_time")


class Application(TimestampMixin, db.Model):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("student_id", "drive_id", name="uq_application_student_drive"),
        Index("ix_applications_drive_status", "drive_id", "status"),
    )

    application_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student_profiles.student_id", ondelete="CASCADE"), nullable=False)
    drive_id = db.Column(db.Integer, db.ForeignKey("drives.drive_id", ondelete="CASCADE"), nullable=False)
    status = db.Column(db.Enum(ApplicationStatus, name="application_status"), nullable=False, default=ApplicationStatus.SUBMITTED)
    submitted_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    student = db.relationship("StudentProfile", back_populates="applications")
    drive = db.relationship("Drive", back_populates="applications")
    outcome = db.relationship("Outcome", back_populates="application", uselist=False, cascade="all, delete-orphan")


class Schedule(TimestampMixin, db.Model):
    __tablename__ = "schedules"

    schedule_id = db.Column(db.Integer, primary_key=True)
    drive_id = db.Column(db.Integer, db.ForeignKey("drives.drive_id", ondelete="CASCADE"), nullable=False, index=True)
    date_time = db.Column(db.DateTime(timezone=True), nullable=False)
    venue = db.Column(db.String(255), nullable=False)
    round_name = db.Column(db.String(100), nullable=False)
    instructions = db.Column(db.Text, nullable=True)

    drive = db.relationship("Drive", back_populates="schedules")


class Outcome(db.Model):
    __tablename__ = "outcomes"

    outcome_id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey("applications.application_id", ondelete="CASCADE"), nullable=False, unique=True)
    proposed_result = db.Column(db.Enum(ResultStatus, name="result_status"), nullable=False)
    proposed_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    proposed_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    reviewed_by = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=True)
    published_at = db.Column(db.DateTime(timezone=True), nullable=True)
    final_result = db.Column(db.Enum(ResultStatus, name="final_result_status"), nullable=True)

    application = db.relationship("Application", back_populates="outcome")
    proposer = db.relationship("User", foreign_keys=[proposed_by])
    reviewer = db.relationship("User", foreign_keys=[reviewed_by])

    @property
    def is_published(self):
        return self.published_at is not None and self.final_result is not None


class AuditEvent(db.Model):
    __tablename__ = "audit_events"
    __table_args__ = (Index("ix_audit_events_entity_timestamp", "entity_type", "entity_id", "timestamp"),)

    event_id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False, index=True)
    action = db.Column(db.String(100), nullable=False)
    entity_type = db.Column(db.String(80), nullable=False)
    entity_id = db.Column(db.String(80), nullable=False)
    timestamp = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    outcome = db.Column(db.String(40), nullable=False)
    details = db.Column(JSONB, nullable=True)

    actor = db.relationship("User")
