from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.extensions import db
from app.models import Application, ApplicationStatus, AuditEvent, Drive, DriveStatus, Outcome, ResultStatus, StudentProfile, User
from app.services.placement import propose_outcome, publish_drive, publish_outcome
from .conftest import login


def test_it_01_valid_student_login_creates_role_session(client, seeded):
    response = login(client, "eligible@test.local")
    assert response.status_code == 302
    with client.session_transaction() as session:
        assert session["_user_id"] == str(seeded["eligible"])


def test_it_02_editing_verified_cgpa_resets_verification(client, seeded, app):
    login(client, "eligible@test.local")
    response = client.post("/student/profile", data={"full_name": "Eligible Student", "email": "eligible@test.local", "phone": "", "usn": "TEST001", "branch": "CSE", "cgpa": "8.30", "backlogs": 0}, follow_redirects=False)
    assert response.status_code == 302
    with app.app_context():
        profile = db.session.scalar(select(StudentProfile).where(StudentProfile.usn == "TEST001"))
        assert profile.verified is False


def test_it_03_eligible_application_creates_one_submitted_record(client, seeded, app):
    login(client, "eligible@test.local")
    assert client.post(f"/student/drives/{seeded['drive']}/apply", data={}).status_code == 302
    with app.app_context():
        application = db.session.scalar(select(Application))
        assert application.status == ApplicationStatus.SUBMITTED


def test_it_04_low_cgpa_application_is_rejected_without_insert(client, seeded, app):
    login(client, "low@test.local")
    assert client.post(f"/student/drives/{seeded['drive']}/apply", data={}).status_code == 302
    with app.app_context():
        assert db.session.scalar(select(Application)) is None


def test_it_05_concurrent_application_requests_store_exactly_one(app, seeded):
    def submit():
        with app.test_client() as parallel_client:
            login(parallel_client, "eligible@test.local")
            return parallel_client.post(f"/student/drives/{seeded['drive']}/apply", data={}).status_code
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _i: submit(), range(2)))
    assert sorted(results) == [302, 409]
    with app.app_context():
        assert len(db.session.scalars(select(Application)).all()) == 1


def test_it_06_recruiter_cannot_access_unassigned_drive(client, seeded):
    login(client, "recruiter@test.local")
    assert client.get(f"/recruiter/drives/{seeded['other_drive']}/applicants").status_code == 403


def test_it_07_outcome_and_application_update_together(app, seeded):
    with app.app_context():
        student = db.session.scalar(select(StudentProfile).where(StudentProfile.user_id == seeded["eligible"]))
        drive = db.session.get(Drive, seeded["drive"])
        application = Application(student_id=student.student_id, drive_id=drive.drive_id)
        db.session.add(application)
        db.session.commit()
        recruiter = db.session.get(User, seeded["recruiter"])
        officer = db.session.get(User, seeded["officer"])
        propose_outcome(recruiter, application, ResultStatus.SELECTED.value)
        publish_outcome(officer, application)
        refreshed = db.session.get(Application, application.application_id)
        assert refreshed.status == ApplicationStatus.SELECTED
        assert refreshed.outcome.is_published


def test_it_08_publishing_drive_audits_actor_and_drive(app, seeded):
    with app.app_context():
        officer = db.session.get(User, seeded["officer"])
        drive = Drive(recruiter_id=db.session.get(Drive, seeded["drive"]).recruiter_id, company_name="Audit Co", job_title="Tester", job_description="Complete", minimum_cgpa="7.0", eligible_branches=["CSE"], maximum_backlogs=0, deadline=datetime.now(timezone.utc) + timedelta(days=3), status=DriveStatus.DRAFT, created_by=officer.user_id)
        db.session.add(drive)
        db.session.commit()
        publish_drive(officer, drive)
        event = db.session.scalar(select(AuditEvent).where(AuditEvent.action == "DRIVE_PUBLISHED"))
        assert event.actor_id == officer.user_id and event.entity_id == str(drive.drive_id)
