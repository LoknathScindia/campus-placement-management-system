from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..models import (
    Application,
    ApplicationStatus,
    Drive,
    DriveStatus,
    Outcome,
    ResultStatus,
    UserRole,
)
from ..repositories import PlacementRepository
from .audit import record
from .eligibility import evaluate
from .errors import AuthorizationError, ConflictError, DomainError


def _now():
    return datetime.now(timezone.utc)


def apply_to_drive(student_user_id, drive_id):
    """Atomically re-evaluate the profile and persist at most one application."""
    student = PlacementRepository.student_for_user(student_user_id)
    if student is None:
        raise AuthorizationError("Only a student account can apply to a drive.")
    drive = PlacementRepository.drive_for_update(drive_id)
    if drive is None:
        raise DomainError("Recruitment drive not found.")

    result = evaluate(student, drive, now=_now())
    if not result.eligible:
        if result.checks.get("not_already_applied") is False:
            raise ConflictError("You have already applied to this drive.")
        raise DomainError(" ".join(result.reasons))

    try:
        with db.session.begin_nested():
            application = Application(student_id=student.student_id, drive_id=drive.drive_id)
            db.session.add(application)
            db.session.flush()
    except IntegrityError as exc:
        raise ConflictError("You have already applied to this drive.") from exc

    db.session.commit()
    return application


def publish_drive(officer, drive):
    if officer.role != UserRole.OFFICER:
        raise AuthorizationError("Only placement officers can publish drives.")
    if drive.status != DriveStatus.DRAFT:
        raise DomainError("Only Draft drives can be published.")
    required = [drive.company_name, drive.job_title, drive.job_description, drive.recruiter_id, drive.deadline]
    if not all(required) or not drive.eligible_branches:
        raise DomainError("Complete the company, role, description, recruiter, deadline and eligible branches before publishing.")
    if drive.deadline <= _now():
        raise DomainError("A drive with a past deadline cannot be published.")
    drive.status = DriveStatus.PUBLISHED
    drive.published_at = _now()
    record(officer.user_id, "DRIVE_PUBLISHED", "Drive", drive.drive_id)
    db.session.commit()
    return drive


def close_drive(officer, drive):
    if officer.role != UserRole.OFFICER:
        raise AuthorizationError("Only placement officers can close drives.")
    if drive.status != DriveStatus.PUBLISHED:
        raise DomainError("Only Published drives can be closed.")
    drive.status = DriveStatus.CLOSED
    record(officer.user_id, "DRIVE_CLOSED", "Drive", drive.drive_id)
    db.session.commit()
    return drive


def verify_profile(officer, student, verified):
    if officer.role != UserRole.OFFICER:
        raise AuthorizationError("Only placement officers can verify profiles.")
    student.verified = verified
    student.verified_by = officer.user_id if verified else None
    student.verified_at = _now() if verified else None
    record(
        officer.user_id,
        "PROFILE_VERIFIED" if verified else "PROFILE_VERIFICATION_REVOKED",
        "StudentProfile",
        student.student_id,
    )
    db.session.commit()
    return student


def ensure_assigned_recruiter(user, drive):
    recruiter = PlacementRepository.recruiter_for_user(user.user_id)
    if user.role != UserRole.RECRUITER or recruiter is None or drive.recruiter_id != recruiter.recruiter_id:
        raise AuthorizationError("You are not assigned to this recruitment drive.")
    return recruiter


def mark_under_review(recruiter_user, application):
    ensure_assigned_recruiter(recruiter_user, application.drive)
    if application.status == ApplicationStatus.SUBMITTED:
        application.status = ApplicationStatus.UNDER_REVIEW
        db.session.commit()
    elif application.status != ApplicationStatus.UNDER_REVIEW:
        raise DomainError("Finalized applications cannot be modified.")
    return application


def propose_outcome(recruiter_user, application, result):
    ensure_assigned_recruiter(recruiter_user, application.drive)
    if application.status not in (ApplicationStatus.SUBMITTED, ApplicationStatus.UNDER_REVIEW):
        raise DomainError("Finalized applications cannot be modified.")
    result = ResultStatus(result)
    if application.status == ApplicationStatus.SUBMITTED:
        application.status = ApplicationStatus.UNDER_REVIEW
    outcome = application.outcome
    if outcome and outcome.is_published:
        raise DomainError("Published outcomes cannot be changed by a recruiter.")
    if outcome is None:
        outcome = Outcome(application_id=application.application_id, proposed_result=result, proposed_by=recruiter_user.user_id)
        db.session.add(outcome)
    else:
        outcome.proposed_result = result
        outcome.proposed_by = recruiter_user.user_id
        outcome.proposed_at = _now()
    record(recruiter_user.user_id, "OUTCOME_PROPOSED", "Application", application.application_id, details={"result": result.value})
    db.session.commit()
    return outcome


def publish_outcome(officer, application):
    if officer.role != UserRole.OFFICER:
        raise AuthorizationError("Only placement officers can publish outcomes.")
    application = PlacementRepository.application_for_update(application.application_id)
    if application is None or application.outcome is None:
        raise DomainError("A recruiter proposal is required before publication.")
    outcome = application.outcome
    if outcome.is_published:
        raise DomainError("This outcome has already been published.")
    outcome.reviewed_by = officer.user_id
    outcome.published_at = _now()
    outcome.final_result = outcome.proposed_result
    application.status = ApplicationStatus(outcome.final_result.value)
    record(officer.user_id, "OUTCOME_PUBLISHED", "Application", application.application_id, details={"result": outcome.final_result.value})
    db.session.commit()
    return outcome
