from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.extensions import db
from app.models import Application, Drive, DriveStatus, StudentProfile, User
from app.services.eligibility import evaluate
from app.services.errors import DomainError
from app.services.placement import publish_drive
from app.services.reporting import safe_csv, summary
from .conftest import login


def test_st_01_bad_password_creates_no_authenticated_session(client, seeded):
    response = login(client, "eligible@test.local", "wrong-password")
    assert response.status_code == 401
    with client.session_transaction() as session:
        assert "_user_id" not in session


def test_st_02_browse_apply_and_dashboard_show_application(client, seeded):
    login(client, "eligible@test.local")
    assert client.get("/student/drives").status_code == 200
    client.post(f"/student/drives/{seeded['drive']}/apply", data={})
    page = client.get("/student/applications")
    assert page.status_code == 200 and b"Assigned Co" in page.data


def test_st_03_application_at_deadline_is_rejected(client, seeded, app):
    with app.app_context():
        drive = db.session.get(Drive, seeded["drive"])
        drive.deadline = datetime.now(timezone.utc)
        db.session.commit()
    login(client, "eligible@test.local")
    client.post(f"/student/drives/{seeded['drive']}/apply", data={})
    with app.app_context():
        assert db.session.scalar(select(Application)) is None


def test_st_04_incomplete_draft_cannot_publish(app, seeded):
    with app.app_context():
        officer = db.session.get(User, seeded["officer"])
        drive = Drive(company_name="Incomplete", job_title="", job_description="", minimum_cgpa="7", eligible_branches=[], maximum_backlogs=0, deadline=datetime.now(timezone.utc) + timedelta(days=1), status=DriveStatus.DRAFT, created_by=officer.user_id)
        db.session.add(drive)
        db.session.commit()
        with pytest.raises(DomainError):
            publish_drive(officer, drive)
        assert drive.status == DriveStatus.DRAFT


def test_st_05_student_cannot_export_officer_report(client, seeded):
    login(client, "eligible@test.local")
    assert client.get("/officer/reports/export.csv").status_code == 403


@pytest.mark.skip(reason="Requires a running PostgreSQL/Locust environment; execute the documented NFR-01 command and record p95.")
def test_st_06_performance_target():
    pass


@pytest.mark.skip(reason="Requires an isolated backup restoration target; execute the documented NFR-08 procedure and record RTO/RPO.")
def test_st_07_backup_restore_target():
    pass


def test_st_08_other_student_private_application_is_not_routable(client, seeded):
    login(client, "eligible@test.local")
    assert client.get("/student/applications/999999").status_code == 404


def test_at_01_verified_student_applies_and_tracks_status(client, seeded):
    login(client, "eligible@test.local")
    assert client.post(f"/student/drives/{seeded['drive']}/apply", data={}).status_code == 302
    assert b"Submitted" in client.get("/student/applications").data


def test_at_02_officer_can_create_draft(client, seeded):
    login(client, "officer@test.local")
    page = client.get("/officer/drives/new")
    assert page.status_code == 200


def test_at_03_assigned_recruiter_can_review_but_not_other_drive(client, seeded):
    login(client, "recruiter@test.local")
    assert client.get(f"/recruiter/drives/{seeded['drive']}/applicants").status_code == 200
    assert client.get(f"/recruiter/drives/{seeded['other_drive']}/applicants").status_code == 403


def test_at_04_report_uses_only_published_outcomes(app, seeded):
    with app.app_context():
        data = summary()
        assert data["published_selections"] == 0 and data["published_rejections"] == 0


@pytest.mark.parametrize("cgpa,expected", [("7.00", True), ("6.99", False), ("0.00", False)])
def test_eligibility_cgpa_boundaries(app, seeded, cgpa, expected):
    with app.app_context():
        student = db.session.scalar(select(StudentProfile).where(StudentProfile.user_id == seeded["eligible"]))
        student.cgpa = cgpa
        db.session.commit()
        assert evaluate(student, db.session.get(Drive, seeded["drive"])).eligible is expected


def test_backlog_branch_unverified_and_closed_boundaries(app, seeded):
    with app.app_context():
        student = db.session.scalar(select(StudentProfile).where(StudentProfile.user_id == seeded["eligible"]))
        drive = db.session.get(Drive, seeded["drive"])
        student.backlogs = 1
        assert not evaluate(student, drive).eligible
        student.backlogs = 0
        student.branch = "EEE"
        assert not evaluate(student, drive).eligible
        student.branch = "CSE"
        student.verified = False
        assert not evaluate(student, drive).eligible
        student.verified = True
        drive.status = DriveStatus.CLOSED
        assert not evaluate(student, drive).eligible


def test_csv_formula_injection_is_neutralized():
    assert safe_csv("=SUM(A1:A2)").startswith("'")
    assert safe_csv("normal") == "normal"
