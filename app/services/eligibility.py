from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select

from ..extensions import db
from ..models import Application, Drive, DriveStatus, StudentProfile


@dataclass
class EligibilityResult:
    eligible: bool
    checks: dict[str, bool] = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


def evaluate(student: StudentProfile | None, drive: Drive, now=None, check_duplicate=True) -> EligibilityResult:
    """Return every applicable eligibility check without trusting a browser value."""
    now = now or datetime.now(timezone.utc)
    checks, reasons = {}, []

    def add(name, passed, reason):
        checks[name] = bool(passed)
        if not passed:
            reasons.append(reason)

    add("authenticated", student is not None, "Sign in with a student account to apply.")
    if student is None:
        return EligibilityResult(False, checks, reasons)

    add("account_active", bool(student.user and student.user.is_active), "Your account is inactive. Contact the placement officer.")
    add("profile_complete", student.is_complete, "Complete your academic profile before applying.")
    add("profile_verified", student.verified, "Your academic profile must be verified by the placement officer.")
    add("drive_published", drive.status == DriveStatus.PUBLISHED, "This recruitment drive is not published.")
    add("before_deadline", now < drive.deadline, "The application deadline has passed.")
    add("eligible_branch", student.branch in (drive.eligible_branches or []), "Your branch is not eligible for this drive.")
    add(
        "minimum_cgpa",
        Decimal(student.cgpa) >= Decimal(drive.minimum_cgpa),
        f"Your CGPA does not meet the minimum requirement of {drive.minimum_cgpa}.",
    )
    add(
        "maximum_backlogs",
        student.backlogs <= drive.maximum_backlogs,
        f"Your active backlog count exceeds the maximum allowed ({drive.maximum_backlogs}).",
    )
    if check_duplicate:
        exists = db.session.scalar(
            select(Application.application_id).where(
                Application.student_id == student.student_id,
                Application.drive_id == drive.drive_id,
            )
        )
        add("not_already_applied", exists is None, "You have already applied to this drive.")
    return EligibilityResult(all(checks.values()), checks, reasons)
