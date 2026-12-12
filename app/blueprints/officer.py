from datetime import date, datetime, time, timezone

from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import or_, select
from werkzeug.security import generate_password_hash

from ..extensions import db
from ..forms import ActionForm, DriveForm, RecruiterForm, ScheduleForm
from ..models import Application, Drive, DriveStatus, Outcome, Recruiter, Schedule, StudentProfile, User, UserRole
from ..security import role_required
from ..services.audit import record
from ..services.errors import DomainError
from ..services.placement import close_drive, publish_drive, publish_outcome, verify_profile
from ..services.reporting import csv_export, summary
from ..timezone import KOLKATA, kolkata_local_to_utc

bp = Blueprint("officer", __name__, url_prefix="/officer")


def report_dates():
    def parse_date(name, at_end=False):
        raw = request.args.get(name, "")
        if not raw:
            return None, ""
        try:
            parsed = date.fromisoformat(raw)
        except ValueError:
            return None, ""
        return datetime.combine(parsed, time.max if at_end else time.min, tzinfo=timezone.utc), raw
    start, start_raw = parse_date("from_date")
    end, end_raw = parse_date("to_date", at_end=True)
    return start, end, start_raw, end_raw


@bp.get("/dashboard")
@role_required(UserRole.OFFICER)
def dashboard():
    students = db.session.scalars(select(StudentProfile).order_by(StudentProfile.created_at.desc()).limit(5)).all()
    pending_outcomes = db.session.scalars(select(Outcome).where(Outcome.published_at.is_(None)).limit(5)).all()
    return render_template("officer/dashboard.html", recent_students=students, pending_outcomes=pending_outcomes, metrics=summary())


@bp.get("/students")
@role_required(UserRole.OFFICER)
def students():
    query = select(StudentProfile).join(User)
    q = request.args.get("q", "").strip()
    branch = request.args.get("branch", "").strip().upper()
    verified = request.args.get("verified", "")
    if q:
        query = query.where(or_(StudentProfile.usn.ilike(f"%{q}%"), User.full_name.ilike(f"%{q}%")))
    if branch:
        query = query.where(StudentProfile.branch == branch)
    if verified in ("true", "false"):
        query = query.where(StudentProfile.verified.is_(verified == "true"))
    rows = db.session.scalars(query.order_by(User.full_name)).all()
    return render_template("officer/students.html", students=rows, action_form=ActionForm(), filters={"q": q, "branch": branch, "verified": verified})


@bp.get("/accounts")
@role_required(UserRole.OFFICER)
def accounts():
    rows = db.session.scalars(select(User).where(User.role.in_([UserRole.STUDENT, UserRole.RECRUITER])).order_by(User.role, User.full_name)).all()
    return render_template("officer/accounts.html", accounts=rows, action_form=ActionForm())


@bp.post("/accounts/<int:user_id>/activation")
@role_required(UserRole.OFFICER)
def account_activation(user_id):
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)
    user = db.session.get(User, user_id)
    if user is None or user.role == UserRole.OFFICER:
        abort(404)
    user.is_active = request.form.get("is_active") == "true"
    record(current_user.user_id, "ACCOUNT_ACTIVATED" if user.is_active else "ACCOUNT_DEACTIVATED", "User", user.user_id)
    db.session.commit()
    flash("Account activation status updated.", "success")
    return redirect(url_for("officer.accounts"))


@bp.post("/students/<int:student_id>/verification")
@role_required(UserRole.OFFICER)
def student_verification(student_id):
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)
    student = db.session.get(StudentProfile, student_id)
    if student is None:
        abort(404)
    verified = request.form.get("verified") == "true"
    verify_profile(current_user, student, verified)
    flash("Student verification status updated.", "success")
    return redirect(url_for("officer.students"))


@bp.route("/recruiters/new", methods=["GET", "POST"])
@role_required(UserRole.OFFICER)
def create_recruiter():
    form = RecruiterForm()
    if form.validate_on_submit():
        existing = db.session.scalar(select(User).where(User.email == form.email.data.lower().strip()))
        if existing:
            flash("A user already exists with that email address.", "danger")
        else:
            user = User(email=form.email.data.lower().strip(), full_name=form.full_name.data.strip(), role=UserRole.RECRUITER, password_hash=generate_password_hash(form.password.data))
            db.session.add(user)
            db.session.flush()
            db.session.add(Recruiter(user_id=user.user_id, company=form.company.data.strip()))
            record(current_user.user_id, "RECRUITER_CREATED", "User", user.user_id)
            db.session.commit()
            flash("Recruiter account created.", "success")
            return redirect(url_for("officer.drives"))
    return render_template("officer/recruiter_form.html", form=form)


def configure_drive_form(form):
    recruiters = db.session.scalars(select(Recruiter).join(User).where(User.is_active.is_(True)).order_by(Recruiter.company)).all()
    form.recruiter_id.choices = [(recruiter.recruiter_id, f"{recruiter.company} - {recruiter.user.full_name}") for recruiter in recruiters]
    return form


def persist_drive(form, drive):
    drive.company_name = form.company_name.data.strip()
    drive.job_title = form.job_title.data.strip()
    drive.job_description = form.job_description.data.strip()
    drive.recruiter_id = form.recruiter_id.data
    drive.minimum_cgpa = form.minimum_cgpa.data
    drive.eligible_branches = form.normalized_branches()
    drive.maximum_backlogs = form.maximum_backlogs.data
    drive.deadline = kolkata_local_to_utc(form.deadline.data)
    return drive


@bp.get("/drives")
@role_required(UserRole.OFFICER)
def drives():
    rows = db.session.scalars(select(Drive).order_by(Drive.created_at.desc())).all()
    return render_template("officer/drives.html", drives=rows, action_form=ActionForm())


@bp.route("/drives/new", methods=["GET", "POST"])
@role_required(UserRole.OFFICER)
def create_drive():
    form = configure_drive_form(DriveForm())
    if form.validate_on_submit():
        drive = Drive(created_by=current_user.user_id)
        persist_drive(form, drive)
        db.session.add(drive)
        db.session.commit()
        flash("Recruitment drive saved as Draft.", "success")
        return redirect(url_for("officer.drives"))
    return render_template("officer/drive_form.html", form=form, drive=None)


@bp.route("/drives/<int:drive_id>/edit", methods=["GET", "POST"])
@role_required(UserRole.OFFICER)
def edit_drive(drive_id):
    drive = db.session.get(Drive, drive_id)
    if drive is None:
        abort(404)
    if drive.status != DriveStatus.DRAFT:
        flash("Only Draft drives may have their eligibility criteria edited.", "warning")
        return redirect(url_for("officer.drives"))
    form = configure_drive_form(DriveForm())
    if request.method == "GET":
        form.company_name.data = drive.company_name
        form.job_title.data = drive.job_title
        form.job_description.data = drive.job_description
        form.recruiter_id.data = drive.recruiter_id
        form.minimum_cgpa.data = drive.minimum_cgpa
        form.eligible_branches.data = ", ".join(drive.eligible_branches)
        form.maximum_backlogs.data = drive.maximum_backlogs
        form.deadline.data = drive.deadline.astimezone(KOLKATA).replace(tzinfo=None)
    if form.validate_on_submit():
        persist_drive(form, drive)
        db.session.commit()
        flash("Draft updated.", "success")
        return redirect(url_for("officer.drives"))
    return render_template("officer/drive_form.html", form=form, drive=drive)


@bp.post("/drives/<int:drive_id>/publish")
@role_required(UserRole.OFFICER)
def publish(drive_id):
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)
    drive = db.session.get(Drive, drive_id)
    if drive is None:
        abort(404)
    try:
        publish_drive(current_user, drive)
    except DomainError as error:
        flash(str(error), "danger")
    else:
        flash("Recruitment drive published.", "success")
    return redirect(url_for("officer.drives"))


@bp.post("/drives/<int:drive_id>/close")
@role_required(UserRole.OFFICER)
def close(drive_id):
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)
    drive = db.session.get(Drive, drive_id)
    if drive is None:
        abort(404)
    try:
        close_drive(current_user, drive)
    except DomainError as error:
        flash(str(error), "danger")
    else:
        flash("Recruitment drive closed to new applications.", "success")
    return redirect(url_for("officer.drives"))


@bp.route("/drives/<int:drive_id>/schedules/new", methods=["GET", "POST"])
@role_required(UserRole.OFFICER)
def create_schedule(drive_id):
    drive = db.session.get(Drive, drive_id)
    if drive is None:
        abort(404)
    form = ScheduleForm()
    if form.validate_on_submit():
        schedule = Schedule(drive_id=drive.drive_id, date_time=kolkata_local_to_utc(form.date_time.data), venue=form.venue.data.strip(), round_name=form.round_name.data.strip(), instructions=(form.instructions.data or "").strip() or None)
        db.session.add(schedule)
        record(current_user.user_id, "INTERVIEW_SCHEDULED", "Schedule", drive.drive_id)
        db.session.commit()
        flash("Interview schedule saved.", "success")
        return redirect(url_for("officer.schedules", drive_id=drive.drive_id))
    return render_template("officer/schedule_form.html", form=form, drive=drive)


@bp.get("/drives/<int:drive_id>/schedules")
@role_required(UserRole.OFFICER)
def schedules(drive_id):
    drive = db.session.get(Drive, drive_id)
    if drive is None:
        abort(404)
    return render_template("officer/schedules.html", drive=drive)


@bp.route("/schedules/<int:schedule_id>/edit", methods=["GET", "POST"])
@role_required(UserRole.OFFICER)
def edit_schedule(schedule_id):
    schedule = db.session.get(Schedule, schedule_id)
    if schedule is None:
        abort(404)
    form = ScheduleForm()
    if request.method == "GET":
        form.date_time.data = schedule.date_time.astimezone(KOLKATA).replace(tzinfo=None)
        form.venue.data = schedule.venue
        form.round_name.data = schedule.round_name
        form.instructions.data = schedule.instructions
    if form.validate_on_submit():
        schedule.date_time = kolkata_local_to_utc(form.date_time.data)
        schedule.venue = form.venue.data.strip()
        schedule.round_name = form.round_name.data.strip()
        schedule.instructions = (form.instructions.data or "").strip() or None
        record(current_user.user_id, "INTERVIEW_SCHEDULE_UPDATED", "Schedule", schedule.schedule_id)
        db.session.commit()
        flash("Interview schedule updated.", "success")
        return redirect(url_for("officer.schedules", drive_id=schedule.drive_id))
    return render_template("officer/schedule_form.html", form=form, drive=schedule.drive, schedule=schedule)


@bp.get("/outcomes")
@role_required(UserRole.OFFICER)
def outcomes():
    rows = db.session.scalars(select(Outcome).where(Outcome.published_at.is_(None)).order_by(Outcome.proposed_at.desc())).all()
    return render_template("officer/outcomes.html", outcomes=rows, action_form=ActionForm())


@bp.post("/outcomes/<int:application_id>/publish")
@role_required(UserRole.OFFICER)
def outcome_publish(application_id):
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)
    application = db.session.get(Application, application_id)
    if application is None:
        abort(404)
    try:
        publish_outcome(current_user, application)
    except DomainError as error:
        flash(str(error), "danger")
    else:
        flash("Final outcome published. The student can now view it.", "success")
    return redirect(url_for("officer.outcomes"))


@bp.get("/reports")
@role_required(UserRole.OFFICER)
def reports():
    branch = request.args.get("branch") or None
    company = request.args.get("company") or None
    drive_id = request.args.get("drive_id", type=int)
    start, end, start_raw, end_raw = report_dates()
    data = summary(branch, company, drive_id, start, end)
    return render_template("officer/reports.html", report=data, filters={"branch": branch or "", "company": company or "", "drive_id": drive_id or "", "from_date": start_raw, "to_date": end_raw})


@bp.get("/reports/export.csv")
@role_required(UserRole.OFFICER)
def report_export():
    branch = request.args.get("branch") or None
    company = request.args.get("company") or None
    drive_id = request.args.get("drive_id", type=int)
    start, end, start_raw, end_raw = report_dates()
    data = summary(branch, company, drive_id, start, end)
    record(current_user.user_id, "REPORT_EXPORTED", "PlacementReport", "filtered", details={"branch": branch, "company": company, "drive_id": drive_id, "from_date": start_raw, "to_date": end_raw})
    db.session.commit()
    return Response(csv_export(data["rows"]), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=placement-summary.csv"})


@bp.get("/audit")
@role_required(UserRole.OFFICER)
def audit():
    from ..models import AuditEvent
    rows = db.session.scalars(select(AuditEvent).order_by(AuditEvent.timestamp.desc()).limit(250)).all()
    return render_template("officer/audit.html", events=rows)
