# Requirements Traceability Matrix

This matrix maps the functional requirements in the supplied SDLC report to the delivered implementation and automated test identifiers. Test execution status is recorded separately in `TEST_EXECUTION_LOG.md`.

| Requirement | Implemented modules and routes | Data model / constraint | Tests |
| --- | --- | --- | --- |
| FR-01 Authenticate users | `auth.login`, `auth.logout`, `auth.change_password`, `security.role_required` | `users.role`, hashed password, active flag | IT-01, ST-01 |
| FR-02 Student profile changes | `student.profile` | `student_profiles`, verification reset in controller | IT-02, AT-01 |
| FR-03 Officer verification | `officer.student_verification`, `services.placement.verify_profile` | verifier and verification timestamp | IT-02, AT-01 |
| FR-04 Published-drive listing | `student.drives`, `student.drive_detail` | `drives.status`, deadline index | ST-02 |
| FR-05 Eligibility validation | `services.eligibility.evaluate`, `services.placement.apply_to_drive` | verified profile, drive criteria | IT-03, IT-04, ST-03, unit boundaries |
| FR-06 Unique atomic application | `student.apply`, `services.placement.apply_to_drive` | `uq_application_student_drive` | IT-03, IT-05 |
| FR-07 Private status and result | `student.applications` | application ownership and published outcome check | ST-08, AT-01 |
| FR-08 Draft-drive management | `officer.create_drive`, `officer.edit_drive` | `drives.status` | ST-04, AT-02 |
| FR-09 Valid publication | `services.placement.publish_drive` | required fields and future deadline | IT-08, ST-04 |
| FR-10 Interview schedule | `officer.create_schedule`, student application display | `schedules.drive_id` | AT-02 workflow |
| FR-11 Assigned recruiter review | `recruiter.applicants`, `services.placement.ensure_assigned_recruiter` | `drives.recruiter_id` | IT-06, AT-03 |
| FR-12 Officer outcome publication | `services.placement.propose_outcome`, `publish_outcome` | one outcome per application | IT-07, AT-02 |
| FR-13 Published-outcome reporting | `officer.reports`, `officer.report_export`, `services.reporting` | joins only `outcomes.published_at IS NOT NULL` | ST-05, AT-04 |
| FR-14 Audit trail | `services.audit.record`, `officer.audit` | append-only route surface for `audit_events` | IT-08 |

## Non-functional requirement implementation

| ID | Implementation or verification procedure |
| --- | --- |
| NFR-01 | `locustfile.py` supplies the documented ordinary-read workload; run result is not claimed until executed. |
| NFR-02 | Backend role/ownership checks, hashed passwords, CSRF, rate-limited login, response headers; authorization tests. |
| NFR-03 | Environment-only secrets, protected routes, secure cookie switch, production HTTPS instructions. |
| NFR-04 | database uniqueness, foreign keys, checks, row locking, and transactional service operations. |
| NFR-05 | clear form errors, keyboard-native controls, responsive styles. |
| NFR-06 | Docker health checks and a production Gunicorn deployment procedure. |
| NFR-07 | application factory, blueprints, services, repositories, tests, migrations. |
| NFR-08 | documented PostgreSQL backup/restore command and RTO/RPO validation procedure. |
| NFR-09 | Docker and native-Windows instructions with Alembic migrations. |
| NFR-10 | `audit_events` record actor, action, entity, timestamp, outcome, and details. |
| NFR-11 | manual browser checklist in `TEST_PLAN.md`. |
| NFR-12 | labels, visible focus, semantic tables, and manual keyboard validation checklist. |
