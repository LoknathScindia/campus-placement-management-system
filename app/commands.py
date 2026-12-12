from datetime import datetime, timedelta, timezone

import click
from flask import current_app
from flask.cli import with_appcontext
from sqlalchemy import select
from werkzeug.security import generate_password_hash

from .extensions import db
from .models import Drive, DriveStatus, Recruiter, StudentProfile, User, UserRole


def get_or_create_user(email, full_name, role, password="DemoPass!2026"):
    user = db.session.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, full_name=full_name, role=role, password_hash=generate_password_hash(password), is_active=True)
        db.session.add(user)
        db.session.flush()
    return user


@click.command("seed-demo")
@with_appcontext
def seed_demo():
    """Create idempotent synthetic development accounts and time-relative drives."""
    if not current_app.config.get("DEMO_SEED_ALLOWED"):
        raise click.ClickException("Demo accounts are disabled in production.")

    officer = get_or_create_user("officer.demo@cpms.local", "Asha Placement Officer", UserRole.OFFICER)
    eligible = get_or_create_user("eligible.student@cpms.local", "Ananya Eligible", UserRole.STUDENT)
    ineligible = get_or_create_user("ineligible.student@cpms.local", "Bharat Ineligible", UserRole.STUDENT)
    unverified = get_or_create_user("unverified.student@cpms.local", "Charan Unverified", UserRole.STUDENT)
    recruiter_one_user = get_or_create_user("recruiter.technova@cpms.local", "Riya Recruiter", UserRole.RECRUITER)
    recruiter_two_user = get_or_create_user("recruiter.cloudspan@cpms.local", "Dinesh Recruiter", UserRole.RECRUITER)

    profiles = [
        (eligible, "DEMO-CSE-001", "CSE", "8.40", 0, True),
        (ineligible, "DEMO-CSE-002", "CSE", "6.00", 1, True),
        (unverified, "DEMO-ISE-003", "ISE", "8.10", 0, False),
    ]
    for user, usn, branch, cgpa, backlogs, verified in profiles:
        profile = db.session.scalar(select(StudentProfile).where(StudentProfile.user_id == user.user_id))
        if profile is None:
            db.session.add(StudentProfile(user_id=user.user_id, usn=usn, branch=branch, cgpa=cgpa, backlogs=backlogs, verified=verified, verified_by=officer.user_id if verified else None, verified_at=datetime.now(timezone.utc) if verified else None))

    db.session.flush()
    recruiter_one = db.session.scalar(select(Recruiter).where(Recruiter.user_id == recruiter_one_user.user_id))
    if recruiter_one is None:
        recruiter_one = Recruiter(user_id=recruiter_one_user.user_id, company="TechNova Systems")
        db.session.add(recruiter_one)
    recruiter_two = db.session.scalar(select(Recruiter).where(Recruiter.user_id == recruiter_two_user.user_id))
    if recruiter_two is None:
        recruiter_two = Recruiter(user_id=recruiter_two_user.user_id, company="CloudSpan Labs")
        db.session.add(recruiter_two)
    db.session.flush()

    if db.session.scalar(select(Drive).where(Drive.company_name == "TechNova Systems", Drive.job_title == "Graduate Software Engineer")) is None:
        db.session.add(Drive(recruiter_id=recruiter_one.recruiter_id, company_name="TechNova Systems", job_title="Graduate Software Engineer", job_description="Synthetic campus opportunity for full-stack engineering graduates.", minimum_cgpa="7.00", eligible_branches=["CSE", "ISE"], maximum_backlogs=0, deadline=datetime.now(timezone.utc) + timedelta(days=14), status=DriveStatus.PUBLISHED, created_by=officer.user_id, published_at=datetime.now(timezone.utc)))
    if db.session.scalar(select(Drive).where(Drive.company_name == "CloudSpan Labs", Drive.job_title == "Cloud Support Associate")) is None:
        db.session.add(Drive(recruiter_id=recruiter_two.recruiter_id, company_name="CloudSpan Labs", job_title="Cloud Support Associate", job_description="Synthetic campus opportunity for cloud operations candidates.", minimum_cgpa="6.50", eligible_branches=["CSE", "ISE", "ECE"], maximum_backlogs=1, deadline=datetime.now(timezone.utc) + timedelta(days=21), status=DriveStatus.PUBLISHED, created_by=officer.user_id, published_at=datetime.now(timezone.utc)))
    if db.session.scalar(select(Drive).where(Drive.company_name == "FutureWorks", Drive.job_title == "Draft Analyst")) is None:
        db.session.add(Drive(recruiter_id=recruiter_one.recruiter_id, company_name="FutureWorks", job_title="Draft Analyst", job_description="Draft example for the officer workflow.", minimum_cgpa="7.00", eligible_branches=["CSE"], maximum_backlogs=0, deadline=datetime.now(timezone.utc) + timedelta(days=30), status=DriveStatus.DRAFT, created_by=officer.user_id))
    db.session.commit()
    click.echo("Synthetic development data created or already present. See README.md for credentials.")
