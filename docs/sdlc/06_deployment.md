# Phase 6 Deployment

Docker Compose starts PostgreSQL and Gunicorn-backed Flask with health checks. The deployment sequence is: review environment variables, start services, apply the Alembic migration, seed synthetic development records only, run smoke tests, and capture actual screenshots. Use HTTPS at the reverse proxy in production, set `SESSION_COOKIE_SECURE=true`, use a non-default secret, and back up before every migration.

Rollback means stopping the release, restoring the approved prior application image/configuration, and restoring or rolling back the database only according to the approved migration and backup plan. Do not downgrade or restore live student data without institutional approval.
