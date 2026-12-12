# Campus Placement Management System

Campus Placement Management System (CPMS) is a Flask and PostgreSQL web application for campus-specific recruitment workflows. It centralizes academic profiles, officer verification, recruitment drives, eligibility evaluation, applications, interview schedules, recruiter proposals, officer-published outcomes, reporting, and audit events.

This academic mini-project is for Software Engineering at B.N.M. Institute of Technology, Department of Computer Science and Engineering, academic year 2026-2027.

| Student | USN |
| --- | --- |
| Loknath Scindia | 1BG24CS191 |
| Pramath G Bharadwaj | 1BG24CS127 |

Guide: Ajay Ganapule, Professor of Practice.

## Features

- Exactly three primary roles: Student, Placement Officer, and Recruiter.
- Session login, adaptive password hashing, CSRF protection, rate-limited login, account activation, safe redirects, role checks, and ownership checks.
- Student profile with CGPA and backlog validation; academic edits reset officer verification.
- Draft, published, and closed recruitment drives with permitted state transitions.
- Structured server-side eligibility result with individual checks and readable failure reasons.
- Transactional duplicate prevention backed by `UNIQUE(student_id, drive_id)`.
- Interview schedules only visible to students who applied to the matching drive.
- Assigned-recruiter applicant review and separate proposed outcomes.
- Officer-only atomic final-outcome publication.
- Published-outcome-only reports, unique selected-student count, safe CSV export, and audit events.
- SDG information page and editable Mermaid SDLC diagrams.

## Technology stack

- Frontend: HTML5, CSS3, local vanilla JavaScript, Jinja2 templates.
- Backend: Python 3.12+, Flask, Flask-Login, Flask-WTF, Flask-SQLAlchemy, Flask-Migrate, Flask-Limiter.
- Database: PostgreSQL 16+ using PostgreSQL enums, JSONB, arrays, foreign keys, checks, indexes, and transactions.
- Quality: pytest, Flask test client, optional Playwright browser smoke test, Locust workload.
- Deployment: Docker, Docker Compose, Gunicorn.

## Architecture

The application factory registers role-oriented blueprints. Browser templates are the presentation tier; route controllers call services for eligibility, workflow, reporting, and audit decisions; repositories and SQLAlchemy models provide the data tier. PostgreSQL is mandatory; SQLite is not configured as a substitute.

See [architecture.mmd](docs/diagrams/architecture.mmd) and [domain_class.mmd](docs/diagrams/domain_class.mmd).

## Project structure

```text
app/                    Flask factory, blueprints, services, models, templates, static assets
migrations/             PostgreSQL Alembic migration
tests/                  PostgreSQL pytest cases and optional Playwright smoke test
docs/                   SDLC phases, diagrams, traceability, test plan, demo guide
scripts/                Live screenshot capture helper
screenshots/            Destination for actual browser screenshots
docker-compose.yml      Flask plus PostgreSQL deployment
PROJECT_STATUS.md       Current milestones, blockers, and truthful verification status
```

## Prerequisites

- Docker Desktop with the Linux engine running, recommended; or
- Python 3.12+, PostgreSQL 16+, and PowerShell 7+.

The demonstration data are synthetic. Do not import real student data without institutional approval, an approved retention policy, and production security review.

## Docker Compose setup (recommended)

```powershell
Copy-Item .env.example .env
# Edit .env and set a long unique SECRET_KEY before use.
docker compose up --build -d
docker compose exec web flask --app wsgi db upgrade
docker compose exec web flask --app wsgi seed-demo
docker compose ps
```

Open [http://localhost:5000](http://localhost:5000). Stop the local stack with:

```powershell
docker compose down
```

Use `docker compose down -v` only when you deliberately want to remove the local PostgreSQL volume and all demonstration records.

## Native Windows setup

1. Install Python 3.12+ from [python.org](https://www.python.org/downloads/windows/) and PostgreSQL 16+ from [postgresql.org](https://www.postgresql.org/download/windows/).
2. Create two databases and a least-privilege local development user, for example `cpms` and `cpms_test`. Keep the test database isolated.
3. In PowerShell from this project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

4. Update `.env` for native PostgreSQL (replace `db` with `localhost`), then load variables in the current PowerShell session:

```powershell
$env:FLASK_ENV = 'development'
$env:SECRET_KEY = 'replace-with-a-long-random-development-secret'
$env:DATABASE_URL = 'postgresql+psycopg://cpms:cpms@localhost:5432/cpms'
$env:TEST_DATABASE_URL = 'postgresql+psycopg://cpms:cpms@localhost:5432/cpms_test'
$env:SESSION_COOKIE_SECURE = 'false'
flask --app wsgi db upgrade
flask --app wsgi seed-demo
flask --app wsgi run --port 5000
```

## Environment variables

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Long random Flask secret; never commit it. |
| `DATABASE_URL` | Primary PostgreSQL SQLAlchemy URL. |
| `TEST_DATABASE_URL` | Isolated PostgreSQL test database URL ending in `_test`. |
| `FLASK_ENV` | Set `development` only for local development/demo seed permission. |
| `SESSION_COOKIE_SECURE` | Set `true` behind production HTTPS; `false` only for local HTTP. |
| `RATELIMIT_STORAGE_URI` | Rate-limit storage; `memory://` is suitable only for one local process. |

## Migration and seed commands

```powershell
# Docker
docker compose exec web flask --app wsgi db upgrade
docker compose exec web flask --app wsgi seed-demo

# Native virtual environment
flask --app wsgi db upgrade
flask --app wsgi seed-demo
```

The seed command is idempotent, development-only, relative-date based, and never runs automatically in production.

## Demo credentials

| Role | Email | Password |
| --- | --- | --- |
| Placement Officer | `officer.demo@cpms.local` | `DemoPass!2026` |
| Eligible Student | `eligible.student@cpms.local` | `DemoPass!2026` |
| Ineligible Student | `ineligible.student@cpms.local` | `DemoPass!2026` |
| Unverified Student | `unverified.student@cpms.local` | `DemoPass!2026` |
| TechNova Recruiter | `recruiter.technova@cpms.local` | `DemoPass!2026` |
| CloudSpan Recruiter | `recruiter.cloudspan@cpms.local` | `DemoPass!2026` |

See [DEMO_GUIDE.md](docs/DEMO_GUIDE.md) for the staged demonstration workflow.

## Testing

The test suite refuses to run without an isolated PostgreSQL `TEST_DATABASE_URL` and does not modify the demonstration database.

```powershell
# Docker
docker compose exec -e TEST_DATABASE_URL=postgresql+psycopg://cpms:cpms@db:5432/cpms_test web pytest -q

# Optional browser smoke test
docker compose exec web playwright install chromium
docker compose exec -e CPMS_BROWSER_BASE_URL=http://localhost:5000 web pytest tests/test_browser.py -q

# NFR-01 performance workload
docker compose exec web locust -f locustfile.py --headless -u 100 -r 10 -t 2m --host http://localhost:5000
```

No test pass result is claimed yet. See [TEST_EXECUTION_LOG.md](docs/TEST_EXECUTION_LOG.md) for actual authoring-environment status and [TEST_PLAN.md](docs/TEST_PLAN.md) for backup/recovery and accessibility procedures.

## Screenshots

Actual running-application screenshot names and capture states are listed in [SCREENSHOTS.md](docs/SCREENSHOTS.md). The directory is empty until the application runs; no simulated screenshots are included.

## SDLC and SDG documentation

- [Requirements traceability](docs/REQUIREMENTS_TRACEABILITY.md)
- [SDG mapping](docs/SDG_MAPPING.md)
- [Planning](docs/sdlc/01_planning.md), [analysis](docs/sdlc/02_requirements_analysis.md), [design](docs/sdlc/03_design.md), [implementation](docs/sdlc/04_implementation.md), [testing](docs/sdlc/05_testing.md), [deployment](docs/sdlc/06_deployment.md), [maintenance](docs/sdlc/07_maintenance.md)
- [Editable Mermaid diagrams](docs/diagrams/)

## Known limitations and future enhancements

- The project has not been run in this authoring workspace because Python and the Docker engine were unavailable; see `PROJECT_STATUS.md`.
- Performance, browser compatibility, backup restoration, and screenshots require execution in a running environment and are documented as pending rather than passed.
- Published outcomes are intentionally immutable to recruiters. A future controlled officer-correction workflow should record superseding audit events rather than silently overwrite a final decision.
- Future work may include institution-approved SSO, stakeholder validation, production accessibility testing, and approved retention/deletion workflows.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| PostgreSQL connection refused | Start Docker Desktop and run `docker compose ps`, or start the local PostgreSQL service and verify host/port 5432. |
| Invalid database credentials | Verify the user, password, database name, and `DATABASE_URL`; recreate only local development credentials as appropriate. |
| Port 5000 already in use | Stop the conflicting process or map another host port in `docker-compose.yml`, then use that URL. |
| Missing Python dependencies | Activate `.venv` and rerun `python -m pip install -r requirements.txt`. |
| Migration failure | Confirm PostgreSQL is reachable, back up the target database, then run `flask --app wsgi db current` and `flask --app wsgi db upgrade`. |
| Docker service will not start | Check `docker compose logs db` and `docker compose logs web`; ensure the Docker Desktop Linux engine is running. |
| Seed command refused | Set `FLASK_ENV=development` only for local development; production seeding is intentionally disabled. |
