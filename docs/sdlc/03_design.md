# Phase 3 Design

The application uses a three-tier design: Jinja templates and browser forms in the presentation layer; Flask blueprints, services, and authorization in the business layer; and PostgreSQL SQLAlchemy models/migrations in the data layer. Mermaid sources are in `../diagrams/` and remain editable.

`Drive.eligible_branches` uses PostgreSQL `ARRAY(VARCHAR)` because the policy is a bounded list stored with a single drive and always evaluated as a unit. Foreign keys, checks, enum statuses, and a unique student-drive key preserve the report's permanent invariants.
