from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user
from sqlalchemy import select

from ..extensions import db
from ..forms import ActionForm, OutcomeForm
from ..models import Application, Drive
from ..repositories import PlacementRepository
from ..security import role_required
from ..services.errors import AuthorizationError, DomainError
from ..services.placement import ensure_assigned_recruiter, mark_under_review, propose_outcome

bp = Blueprint("recruiter", __name__, url_prefix="/recruiter")


def assigned_drive(drive_id):
    drive = db.session.get(Drive, drive_id)
    if drive is None:
        abort(404)
    try:
        ensure_assigned_recruiter(current_user, drive)
    except AuthorizationError:
        abort(403)
    return drive


@bp.get("/dashboard")
@role_required("RECRUITER")
def dashboard():
    recruiter = PlacementRepository.recruiter_for_user(current_user.user_id)
    if recruiter is None:
        abort(403)
    drives = db.session.scalars(select(Drive).where(Drive.recruiter_id == recruiter.recruiter_id).order_by(Drive.deadline)).all()
    return render_template("recruiter/dashboard.html", drives=drives)


@bp.get("/drives/<int:drive_id>/applicants")
@role_required("RECRUITER")
def applicants(drive_id):
    drive = assigned_drive(drive_id)
    applications = db.session.scalars(select(Application).where(Application.drive_id == drive.drive_id).order_by(Application.submitted_at)).all()
    return render_template("recruiter/applicants.html", drive=drive, applications=applications, action_form=ActionForm(), outcome_form=OutcomeForm())


@bp.post("/applications/<int:application_id>/review")
@role_required("RECRUITER")
def review(application_id):
    form = ActionForm()
    if not form.validate_on_submit():
        abort(400)
    application = db.session.get(Application, application_id)
    if application is None:
        abort(404)
    try:
        mark_under_review(current_user, application)
    except AuthorizationError:
        abort(403)
    except DomainError as error:
        flash(str(error), "danger")
    else:
        flash("Application is now under review.", "success")
    return redirect(url_for("recruiter.applicants", drive_id=application.drive_id))


@bp.post("/applications/<int:application_id>/outcome")
@role_required("RECRUITER")
def submit_outcome(application_id):
    application = db.session.get(Application, application_id)
    if application is None:
        abort(404)
    form = OutcomeForm()
    if not form.validate_on_submit():
        flash("Select a valid proposed outcome.", "danger")
        return redirect(url_for("recruiter.applicants", drive_id=application.drive_id))
    try:
        propose_outcome(current_user, application, form.proposed_result.data)
    except AuthorizationError:
        abort(403)
    except DomainError as error:
        flash(str(error), "danger")
    else:
        flash("Outcome proposal sent to the placement officer for review.", "success")
    return redirect(url_for("recruiter.applicants", drive_id=application.drive_id))
