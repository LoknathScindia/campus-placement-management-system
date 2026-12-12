# Phase 1 Planning

## Problem and scope

CPMS replaces disconnected spreadsheets, email, and messaging workflows with a campus-specific recruitment portal. The scope includes student profiles, verified eligibility, drives, applications, schedules, outcomes, reports, and audit events. Payroll, offer signing, AI ranking, external recruiter integrations, and real student data imports are excluded.

## Feasibility and schedule

The report proposes six weeks: requirements (week 1), design (week 2), implementation (weeks 3-4), testing (week 5), and deployment/review (week 6). Flask, PostgreSQL, Docker, and browser templates are open-source and suitable for a small academic deployment.

## Risks and controls

| Risk | Control |
| --- | --- |
| Unauthorized academic-data disclosure | backend RBAC, ownership checks, generic errors, audit events |
| Duplicate applications | transaction plus database unique constraint |
| Incorrect eligibility | independently tested server-side eligibility service |
| Environment inconsistency | Docker Compose, `.env.example`, migration instructions |
| Data loss | daily encrypted backups and restoration drill procedure |
