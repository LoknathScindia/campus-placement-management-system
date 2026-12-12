from datetime import datetime
from decimal import Decimal

from flask_wtf import FlaskForm
from wtforms import BooleanField, DecimalField, IntegerField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.fields.datetime import DateTimeLocalField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional, ValidationError

from .models import ResultStatus


class LoginForm(FlaskForm):
    email = StringField("Email address", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(), Length(max=256)])
    submit = SubmitField("Sign in")


class PasswordChangeForm(FlaskForm):
    current_password = PasswordField("Current password", validators=[DataRequired()])
    password = PasswordField("New password", validators=[DataRequired(), Length(min=12, max=128), EqualTo("confirm", "Passwords must match.")])
    confirm = PasswordField("Confirm new password", validators=[DataRequired()])
    submit = SubmitField("Change password")


class StudentProfileForm(FlaskForm):
    full_name = StringField("Full name", validators=[DataRequired(), Length(max=160)])
    email = StringField("Email address", validators=[DataRequired(), Email(), Length(max=255)])
    phone = StringField("Phone number", validators=[Optional(), Length(max=25)])
    usn = StringField("University Seat Number", validators=[DataRequired(), Length(max=32)])
    branch = SelectField("Branch", choices=[("CSE", "CSE"), ("ISE", "ISE"), ("ECE", "ECE"), ("EEE", "EEE"), ("ME", "ME")], validators=[DataRequired()])
    cgpa = DecimalField("CGPA", places=2, validators=[DataRequired(), NumberRange(min=Decimal("0"), max=Decimal("10"))])
    backlogs = IntegerField("Active backlogs", validators=[DataRequired(), NumberRange(min=0)])
    submit = SubmitField("Save profile")


class RecruiterForm(FlaskForm):
    full_name = StringField("Recruiter name", validators=[DataRequired(), Length(max=160)])
    email = StringField("Recruiter email", validators=[DataRequired(), Email(), Length(max=255)])
    company = StringField("Company", validators=[DataRequired(), Length(max=160)])
    password = PasswordField("Temporary password", validators=[DataRequired(), Length(min=12, max=128)])
    submit = SubmitField("Create recruiter")


class DriveForm(FlaskForm):
    company_name = StringField("Company name", validators=[DataRequired(), Length(max=160)])
    job_title = StringField("Job title", validators=[DataRequired(), Length(max=160)])
    job_description = TextAreaField("Job description", validators=[DataRequired(), Length(max=4000)])
    recruiter_id = SelectField("Assigned recruiter", coerce=int, validators=[DataRequired()])
    minimum_cgpa = DecimalField("Minimum CGPA", places=2, validators=[DataRequired(), NumberRange(min=Decimal("0"), max=Decimal("10"))])
    eligible_branches = StringField("Eligible branches", validators=[DataRequired(), Length(max=200)], description="Comma-separated values, for example CSE, ISE")
    maximum_backlogs = IntegerField("Maximum active backlogs", validators=[DataRequired(), NumberRange(min=0)])
    deadline = DateTimeLocalField("Application deadline", format="%Y-%m-%dT%H:%M", validators=[DataRequired()])
    submit = SubmitField("Save draft")

    def normalized_branches(self):
        values = [value.strip().upper() for value in self.eligible_branches.data.split(",") if value.strip()]
        if not values:
            raise ValidationError("Provide at least one eligible branch.")
        return sorted(set(values))

    def validate_eligible_branches(self, field):
        if not [value.strip() for value in field.data.split(",") if value.strip()]:
            raise ValidationError("Provide at least one eligible branch.")


class ScheduleForm(FlaskForm):
    date_time = DateTimeLocalField("Interview date and time", format="%Y-%m-%dT%H:%M", validators=[DataRequired()])
    venue = StringField("Venue or meeting link", validators=[DataRequired(), Length(max=255)])
    round_name = StringField("Interview round", validators=[DataRequired(), Length(max=100)])
    instructions = TextAreaField("Instructions", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Save schedule")


class OutcomeForm(FlaskForm):
    proposed_result = SelectField("Proposed outcome", choices=[(ResultStatus.SELECTED.value, "Selected"), (ResultStatus.REJECTED.value, "Rejected")], validators=[DataRequired()])
    submit = SubmitField("Submit proposal")


class ActionForm(FlaskForm):
    submit = SubmitField("Confirm")
