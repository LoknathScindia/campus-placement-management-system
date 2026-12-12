from datetime import datetime, timezone

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func, select

from ..extensions import db
from ..forms import ActionForm, StudentProfileForm
from ..models import Application, ApplicationStatus, Drive, DriveStatus, Outcome, StudentProfile, User
from ..repositories import PlacementRepository
from ..security import role_required
from ..services.eligibility import evaluate
from ..services.errors import ConflictError, DomainError
from ..services.placement import apply_to_drive

bp = Blueprint("student", __name__, url_prefix="/student")


def current_profile():
    profile = PlacementRepository.student_for_user(current_user.user_id)
    if profile is None:
        abort(403)
    return profile


@bp.get("/dashboard")
@role_required("STUDENT")
def dashboard():
    profile = current_profile()
    now = datetime.now(timezone.utc)
    drives = db.session.scalars(select(Drive).where(Drive.status == DriveStatus.PUBLISHED).order_by(Drive.deadline)).all()
    applications = db.session.scalars(select(Application).where(Application.student_id == profile.student_id)).all()
    upcoming_schedules = sum(1 for application in applications for schedule in application.drive.schedules if schedule.date_time > now)
    published_results = sum(1 for application in applications if application.outcome and application.outcome.is_published)
    return render_template(
        "student/dashboard.html",
        profile=profile,
        available_drives=len(drives),
        eligible_drives=sum(evaluate(profile, drive).eligible for drive in drives),
        applications=len(applications),
        under_review=sum(application.status == ApplicationStatus.UNDER_REVIEW for application in applications),
        upcoming_schedules=upcoming_schedules,
        published_results=published_results,
        recent_drives=drives[:5],
    )


@bp.route("/profile", methods=["GET", "POST"])
@role_required("STUDENT")
def profile():
    profile = current_profile()
    form = StudentProfileForm()
    if request.method == "GET":
        form.full_name.data = current_user.full_name
        form.email.data = current_user.email
        form.phone.data = profile.phone
        form.usn.data = profile.usn
        form.branch.data = profile.branch
        form.cgpa.data = profile.cgpa
        form.backlogs.data = profile.backlogs
    if form.validate_on_submit():
        duplicate_email = db.session.scalar(select(User).where(User.email == form.email.data.lower().strip(), User.user_id != current_user.user_id))
        duplicate_usn = db.session.scalar(select(StudentProfile).where(StudentProfile.usn == form.usn.data.strip().upper(), StudentProfile.student_id != profile.student_id))
        if duplicate_email or duplicate_usn:
            flash("Email address and USN must both be unique.", "danger")
        else:
            academic_changed = any((
                profile.branch != form.branch.data,
                profile.cgpa != form.cgpa.data,
                profile.backlogs != form.backlogs.data,
            ))
            current_user.full_name = form.full_name.data.strip()
            current_user.email = form.email.data.lower().strip()
            profile.phone = (form.phone.data or "").strip() or None
            profile.usn = form.usn.data.strip().upper()
            profile.branch = form.branch.data
            profile.cgpa = form.cgpa.data
            profile.backlogs = form.backlogs.data
            if academic_changed and profile.verified:
                profile.verified = False
                profile.verified_by = None
                profile.verified_at = None
                flash("Academic changes were saved. Your profile now needs placement-officer verification again.", "warning")
            else:
                flash("Profile saved.", "success")
            db.session.commit()
            return redirect(url_for("student.profile"))
    return render_template("student/profile.html", form=form, profile=profile)


@bp.get("/drives")
@role_required("STUDENT")
def drives():
    profile = current_profile()
    query = select(Drive).where(Drive.status == DriveStatus.PUBLISHED)
    search = request.args.get("q", "").strip()
    branch = request.args.get("branch", "").strip().upper()
    if search:
        query = query.where((Drive.company_name.ilike(f"%{search}%")) | (Drive.job_title.ilike(f"%{search}%")))
    if branch:
        query = query.where(Drive.eligible_branches.any(branch))
    drives = db.session.scalars(query.order_by(Drive.deadline)).all()
    return render_template("student/drives.html", drives=drives, profile=profile, eligibility={drive.drive_id: evaluate(profile, drive) for drive in drives}, search=search, branch=branch)


@bp.get("/drives/<int:drive_id>")
@role_required("STUDENT")
def drive_detail(drive_id):
    profile = current_profile()
    drive = db.session.get(Drive, drive_id)
    if drive is None or drive.status != DriveStatus.PUBLISHED:
        abort(404)
    return render_template("student/drive_detail.html", drive=drive, eligibility=evaluate(profile, drive), action_form=ActionForm())


@bp.post("/drives/<int:drive_id>/apply")
@role_required("STUDENT")
def apply(drive_id):
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)
    try:
        application = apply_to_drive(current_user.user_id, drive_id)
    except ConflictError as error:
        flash(str(error), "warning")
        return redirect(url_for("student.drive_detail", drive_id=drive_id)), 409
    except DomainError as error:
        flash(str(error), "danger")
        return redirect(url_for("student.drive_detail", drive_id=drive_id))
    flash(f"Application submitted for {application.drive.company_name}.", "success")
    return redirect(url_for("student.applications"))


@bp.get("/applications")
@role_required("STUDENT")
def applications():
    profile = current_profile()
    rows = db.session.scalars(select(Application).where(Application.student_id == profile.student_id).order_by(Application.submitted_at.desc())).all()
    return render_template("student/applications.html", applications=rows)
