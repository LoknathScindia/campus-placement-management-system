from werkzeug.security import check_password_hash, generate_password_hash

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import select

from ..extensions import db, limiter
from ..forms import LoginForm, PasswordChangeForm
from ..models import User, UserRole
from ..security import is_safe_redirect_url

bp = Blueprint("auth", __name__, url_prefix="/auth")


def dashboard_for(role):
    return {
        UserRole.STUDENT: "student.dashboard",
        UserRole.OFFICER: "officer.dashboard",
        UserRole.RECRUITER: "recruiter.dashboard",
    }[role]


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for(dashboard_for(current_user.role)))
    form = LoginForm()
    if form.validate_on_submit():
        user = db.session.scalar(select(User).where(User.email == form.email.data.lower().strip()))
        if user is None or not user.is_active or not check_password_hash(user.password_hash, form.password.data):
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html", form=form), 401
        login_user(user, remember=False)
        from flask import session
        session.permanent = True
        target = request.args.get("next")
        if target and is_safe_redirect_url(target):
            return redirect(target)
        return redirect(url_for(dashboard_for(user.role)))
    return render_template("auth/login.html", form=form)


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "success")
    return redirect(url_for("auth.login"))


@bp.route("/password", methods=["GET", "POST"])
@login_required
def change_password():
    form = PasswordChangeForm()
    if form.validate_on_submit():
        if not check_password_hash(current_user.password_hash, form.current_password.data):
            flash("The current password is incorrect.", "danger")
        else:
            current_user.password_hash = generate_password_hash(form.password.data)
            db.session.commit()
            flash("Password changed. Use the new password next time you sign in.", "success")
            return redirect(url_for(dashboard_for(current_user.role)))
    return render_template("auth/change_password.html", form=form)
