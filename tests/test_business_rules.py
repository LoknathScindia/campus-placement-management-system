from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.extensions import db
from app.models import Application, Drive, DriveStatus, Outcome, ResultStatus, StudentProfile, User
from app.services.eligibility import evaluate
from app.services.errors import DomainError
from app.services.placement import close_drive, propose_outcome
from .conftest import login


def test_invalid_cgpa_is_rejected_by_model(app, seeded):
    with app.app_context():
        student = db.session.scalar(select(StudentProfile).where(StudentProfile.user_id == seeded["eligible"]))
        with pytest.raises(ValueError):
            student.cgpa = "10.01"


def test_maximum_allowed_backlog_boundary_is_eligible(app, seeded):
    with app.app_context():
        student = db.session.scalar(select(StudentProfile).where(StudentProfile.user_id == seeded["eligible"]))
        drive = db.session.get(Drive, seeded["drive"])
        drive.maximum_backlogs = 1
        student.backlogs = 1
        assert evaluate(student, drive).eligible


def test_incomplete_profile_and_draft_drive_are_ineligible(app, seeded):
    with app.app_context():
        student = db.session.scalar(select(StudentProfile).where(StudentProfile.user_id == seeded["eligible"]))
        drive = db.session.get(Drive, seeded["drive"])
        student.usn = ""
        assert not evaluate(student, drive).eligible
        student.usn = "TEST001"
        drive.status = DriveStatus.DRAFT
        assert not evaluate(student, drive).eligible


def test_invalid_drive_transition_from_draft_to_closed_is_rejected(app, seeded):
    with app.app_context():
        officer = db.session.get(User, seeded["officer"])
        drive = db.session.get(Drive, seeded["drive"])
        drive.status = DriveStatus.DRAFT
        with pytest.raises(DomainError):
            close_drive(officer, drive)


def test_unpublished_proposal_is_not_student_final_result(client, seeded, app):
    with app.app_context():
        student = db.session.scalar(select(StudentProfile).where(StudentProfile.user_id == seeded["eligible"]))
        application = Application(student_id=student.student_id, drive_id=seeded["drive"])
        db.session.add(application)
        db.session.commit()
        recruiter = db.session.get(User, seeded["recruiter"])
        propose_outcome(recruiter, application, ResultStatus.SELECTED.value)
    login(client, "eligible@test.local")
    page = client.get("/student/applications")
    assert b"Pending officer publication" in page.data
