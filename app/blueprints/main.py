from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user

from ..models import UserRole

bp = Blueprint("main", __name__)


@bp.get("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for({UserRole.STUDENT: "student.dashboard", UserRole.OFFICER: "officer.dashboard", UserRole.RECRUITER: "recruiter.dashboard"}[current_user.role]))
    return redirect(url_for("auth.login"))


@bp.get("/sdg")
def sdg():
    return render_template("main/sdg.html")
