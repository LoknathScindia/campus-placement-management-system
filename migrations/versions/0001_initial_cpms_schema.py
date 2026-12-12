"""initial CPMS PostgreSQL schema

Revision ID: 0001_initial_cpms
Revises:
Create Date: 2026-12-12
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial_cpms"
down_revision = None
branch_labels = None
depends_on = None

user_role = postgresql.ENUM("STUDENT", "OFFICER", "RECRUITER", name="user_role")
drive_status = postgresql.ENUM("DRAFT", "PUBLISHED", "CLOSED", name="drive_status")
application_status = postgresql.ENUM("SUBMITTED", "UNDER_REVIEW", "SELECTED", "REJECTED", name="application_status")
result_status = postgresql.ENUM("SELECTED", "REJECTED", name="result_status")
final_result_status = postgresql.ENUM("SELECTED", "REJECTED", name="final_result_status")


def upgrade():
    bind = op.get_bind()
    for enum in (user_role, drive_status, application_status, result_status, final_result_status):
        enum.create(bind, checkfirst=True)

    op.create_table(
        "users",
        sa.Column("user_id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=160), nullable=False),
        sa.Column("role", user_role, nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_index("ix_users_email", "users", ["email"])
    op.create_index("ix_users_role", "users", ["role"])
    op.create_table(
        "student_profiles",
        sa.Column("student_id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("usn", sa.String(length=32), nullable=False),
        sa.Column("branch", sa.String(length=32), nullable=False),
        sa.Column("cgpa", sa.Numeric(4, 2), nullable=False),
        sa.Column("backlogs", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("phone", sa.String(length=25)),
        sa.Column("verified", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("verified_by", sa.Integer(), sa.ForeignKey("users.user_id")),
        sa.Column("verified_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("cgpa >= 0 AND cgpa <= 10", name="ck_student_cgpa_range"),
        sa.CheckConstraint("backlogs >= 0", name="ck_student_backlogs_nonnegative"),
        sa.UniqueConstraint("user_id", name="uq_student_profiles_user_id"),
        sa.UniqueConstraint("usn", name="uq_student_profiles_usn"),
    )
    op.create_index("ix_student_profiles_usn", "student_profiles", ["usn"])
    op.create_index("ix_student_profiles_branch_verified", "student_profiles", ["branch", "verified"])
    op.create_table(
        "recruiters",
        sa.Column("recruiter_id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False),
        sa.Column("company", sa.String(length=160), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", name="uq_recruiters_user_id"),
    )
    op.create_table(
        "drives",
        sa.Column("drive_id", sa.Integer(), primary_key=True),
        sa.Column("recruiter_id", sa.Integer(), sa.ForeignKey("recruiters.recruiter_id")),
        sa.Column("company_name", sa.String(length=160), nullable=False),
        sa.Column("job_title", sa.String(length=160), nullable=False),
        sa.Column("job_description", sa.Text(), nullable=False),
        sa.Column("minimum_cgpa", sa.Numeric(4, 2), nullable=False),
        sa.Column("eligible_branches", postgresql.ARRAY(sa.String(length=32)), nullable=False),
        sa.Column("maximum_backlogs", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("deadline", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", drive_status, nullable=False, server_default="DRAFT"),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.user_id"), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("minimum_cgpa >= 0 AND minimum_cgpa <= 10", name="ck_drive_minimum_cgpa_range"),
        sa.CheckConstraint("maximum_backlogs >= 0", name="ck_drive_max_backlogs_nonnegative"),
    )
    op.create_index("ix_drives_recruiter_id", "drives", ["recruiter_id"])
    op.create_index("ix_drives_status_deadline", "drives", ["status", "deadline"])
    op.create_table(
        "applications",
        sa.Column("application_id", sa.Integer(), primary_key=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("student_profiles.student_id", ondelete="CASCADE"), nullable=False),
        sa.Column("drive_id", sa.Integer(), sa.ForeignKey("drives.drive_id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", application_status, nullable=False, server_default="SUBMITTED"),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("student_id", "drive_id", name="uq_application_student_drive"),
    )
    op.create_index("ix_applications_drive_status", "applications", ["drive_id", "status"])
    op.create_table(
        "schedules",
        sa.Column("schedule_id", sa.Integer(), primary_key=True),
        sa.Column("drive_id", sa.Integer(), sa.ForeignKey("drives.drive_id", ondelete="CASCADE"), nullable=False),
        sa.Column("date_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("venue", sa.String(length=255), nullable=False),
        sa.Column("round_name", sa.String(length=100), nullable=False),
        sa.Column("instructions", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_schedules_drive_id", "schedules", ["drive_id"])
    op.create_table(
        "outcomes",
        sa.Column("outcome_id", sa.Integer(), primary_key=True),
        sa.Column("application_id", sa.Integer(), sa.ForeignKey("applications.application_id", ondelete="CASCADE"), nullable=False),
        sa.Column("proposed_result", result_status, nullable=False),
        sa.Column("proposed_by", sa.Integer(), sa.ForeignKey("users.user_id"), nullable=False),
        sa.Column("proposed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_by", sa.Integer(), sa.ForeignKey("users.user_id")),
        sa.Column("published_at", sa.DateTime(timezone=True)),
        sa.Column("final_result", final_result_status),
        sa.UniqueConstraint("application_id", name="uq_outcomes_application_id"),
    )
    op.create_table(
        "audit_events",
        sa.Column("event_id", sa.Integer(), primary_key=True),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.user_id"), nullable=False),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("entity_type", sa.String(length=80), nullable=False),
        sa.Column("entity_id", sa.String(length=80), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("outcome", sa.String(length=40), nullable=False),
        sa.Column("details", postgresql.JSONB()),
    )
    op.create_index("ix_audit_events_actor_id", "audit_events", ["actor_id"])
    op.create_index("ix_audit_events_timestamp", "audit_events", ["timestamp"])
    op.create_index("ix_audit_events_entity_timestamp", "audit_events", ["entity_type", "entity_id", "timestamp"])


def downgrade():
    op.drop_table("audit_events")
    op.drop_table("outcomes")
    op.drop_table("schedules")
    op.drop_table("applications")
    op.drop_table("drives")
    op.drop_table("recruiters")
    op.drop_table("student_profiles")
    op.drop_table("users")
    bind = op.get_bind()
    for enum in (final_result_status, result_status, application_status, drive_status, user_role):
        enum.drop(bind, checkfirst=True)
