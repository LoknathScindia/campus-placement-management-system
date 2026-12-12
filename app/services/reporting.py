import csv
from io import StringIO

from sqlalchemy import func, select

from ..extensions import db
from ..models import Application, ApplicationStatus, Drive, DriveStatus, Outcome, StudentProfile


def safe_csv(value):
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def filtered_published_outcomes(branch=None, company=None, drive_id=None, published_from=None, published_to=None):
    statement = (
        select(Application, StudentProfile, Drive, Outcome)
        .join(StudentProfile, Application.student_id == StudentProfile.student_id)
        .join(Drive, Application.drive_id == Drive.drive_id)
        .join(Outcome, Outcome.application_id == Application.application_id)
        .where(Outcome.published_at.is_not(None))
    )
    if branch:
        statement = statement.where(StudentProfile.branch == branch)
    if company:
        statement = statement.where(Drive.company_name.ilike(f"%{company}%"))
    if drive_id:
        statement = statement.where(Drive.drive_id == drive_id)
    if published_from:
        statement = statement.where(Outcome.published_at >= published_from)
    if published_to:
        statement = statement.where(Outcome.published_at <= published_to)
    return db.session.execute(statement.order_by(Outcome.published_at.desc())).all()


def summary(branch=None, company=None, drive_id=None, published_from=None, published_to=None):
    rows = filtered_published_outcomes(branch, company, drive_id, published_from, published_to)
    selected = [row for row in rows if row.Outcome.final_result.value == "SELECTED"]
    rejected = [row for row in rows if row.Outcome.final_result.value == "REJECTED"]
    selected_students = {row.StudentProfile.student_id for row in selected}
    total_students = db.session.scalar(select(func.count(StudentProfile.student_id))) or 0
    verified_students = db.session.scalar(select(func.count(StudentProfile.student_id)).where(StudentProfile.verified.is_(True))) or 0
    published_drives = db.session.scalar(select(func.count(Drive.drive_id)).where(Drive.status == DriveStatus.PUBLISHED)) or 0
    applications_received = db.session.scalar(select(func.count(Application.application_id))) or 0
    by_branch, by_company = {}, {}
    for row in selected:
        by_branch[row.StudentProfile.branch] = by_branch.get(row.StudentProfile.branch, 0) + 1
        by_company[row.Drive.company_name] = by_company.get(row.Drive.company_name, 0) + 1
    return {
        "total_students": total_students,
        "verified_students": verified_students,
        "published_drives": published_drives,
        "applications_received": applications_received,
        "published_selections": len(selected),
        "published_rejections": len(rejected),
        "unique_students_selected": len(selected_students),
        "branch_summary": by_branch,
        "company_summary": by_company,
        "rows": rows,
    }


def csv_export(rows):
    stream = StringIO()
    writer = csv.writer(stream)
    writer.writerow(["USN", "Student", "Branch", "Company", "Job title", "Final result", "Published at"])
    for row in rows:
        writer.writerow([
            safe_csv(row.StudentProfile.usn), safe_csv(row.StudentProfile.user.full_name), safe_csv(row.StudentProfile.branch),
            safe_csv(row.Drive.company_name), safe_csv(row.Drive.job_title), safe_csv(row.Outcome.final_result.value), row.Outcome.published_at.isoformat(),
        ])
    return stream.getvalue()
