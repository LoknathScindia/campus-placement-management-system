import os
from datetime import datetime, timedelta, timezone

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.config import Config
from app.extensions import db
from app.models import Drive, DriveStatus, Recruiter, StudentProfile, User, UserRole


class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    RATELIMIT_ENABLED = False
    SQLALCHEMY_DATABASE_URI = os.environ.get("TEST_DATABASE_URL")


@pytest.fixture(scope="session")
def app():
    test_url = os.environ.get("TEST_DATABASE_URL")
    production_url = os.environ.get("DATABASE_URL")
    if not test_url:
        pytest.skip("TEST_DATABASE_URL is required; tests never use the normal demonstration database.")
    if test_url == production_url or not test_url.rstrip("/").endswith(("_test", "_test/")):
        raise RuntimeError("Refusing to run tests against a non-isolated PostgreSQL test database.")
    application = create_app(TestConfig)
    with application.app_context():
        db.drop_all()
        db.create_all()
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture(autouse=True)
def clean_database(app):
    with app.app_context():
        for table in reversed(db.metadata.sorted_tables):
            db.session.execute(table.delete())
        db.session.commit()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def seeded(app):
    with app.app_context():
        password = generate_password_hash("DemoPass!2026")
        officer = User(email="officer@test.local", full_name="Officer", role=UserRole.OFFICER, password_hash=password)
        eligible_user = User(email="eligible@test.local", full_name="Eligible Student", role=UserRole.STUDENT, password_hash=password)
        low_user = User(email="low@test.local", full_name="Low Student", role=UserRole.STUDENT, password_hash=password)
        second_student_user = User(email="other@test.local", full_name="Other Student", role=UserRole.STUDENT, password_hash=password)
        recruiter_user = User(email="recruiter@test.local", full_name="Assigned Recruiter", role=UserRole.RECRUITER, password_hash=password)
        other_recruiter_user = User(email="other-recruiter@test.local", full_name="Other Recruiter", role=UserRole.RECRUITER, password_hash=password)
        db.session.add_all([officer, eligible_user, low_user, second_student_user, recruiter_user, other_recruiter_user])
        db.session.flush()
        eligible = StudentProfile(user_id=eligible_user.user_id, usn="TEST001", branch="CSE", cgpa="8.20", backlogs=0, verified=True, verified_by=officer.user_id, verified_at=datetime.now(timezone.utc))
        low = StudentProfile(user_id=low_user.user_id, usn="TEST002", branch="CSE", cgpa="6.00", backlogs=0, verified=True, verified_by=officer.user_id, verified_at=datetime.now(timezone.utc))
        other = StudentProfile(user_id=second_student_user.user_id, usn="TEST003", branch="ISE", cgpa="8.10", backlogs=0, verified=True, verified_by=officer.user_id, verified_at=datetime.now(timezone.utc))
        assigned = Recruiter(user_id=recruiter_user.user_id, company="Assigned Co")
        unassigned = Recruiter(user_id=other_recruiter_user.user_id, company="Other Co")
        db.session.add_all([eligible, low, other, assigned, unassigned])
        db.session.flush()
        drive = Drive(recruiter_id=assigned.recruiter_id, company_name="Assigned Co", job_title="Engineer", job_description="A valid test role", minimum_cgpa="7.00", eligible_branches=["CSE", "ISE"], maximum_backlogs=0, deadline=datetime.now(timezone.utc) + timedelta(days=2), status=DriveStatus.PUBLISHED, created_by=officer.user_id, published_at=datetime.now(timezone.utc))
        other_drive = Drive(recruiter_id=unassigned.recruiter_id, company_name="Other Co", job_title="Analyst", job_description="Other test role", minimum_cgpa="7.00", eligible_branches=["CSE"], maximum_backlogs=0, deadline=datetime.now(timezone.utc) + timedelta(days=2), status=DriveStatus.PUBLISHED, created_by=officer.user_id, published_at=datetime.now(timezone.utc))
        db.session.add_all([drive, other_drive])
        db.session.commit()
        return {"officer": officer.user_id, "eligible": eligible.user_id, "low": low.user_id, "other": other.user_id, "recruiter": recruiter_user.user_id, "other_recruiter": other_recruiter_user.user_id, "drive": drive.drive_id, "other_drive": other_drive.drive_id}


def login(client, email, password="DemoPass!2026"):
    return client.post("/auth/login", data={"email": email, "password": password}, follow_redirects=False)
