# Live Demonstration Guide

## Development accounts

Run `flask --app wsgi seed-demo` only in development after migrations.

| Role | Email | Password | Intended demonstration |
| --- | --- | --- | --- |
| Placement officer | `officer.demo@cpms.local` | `DemoPass!2026` | Verification, drives, schedules, outcomes, reports, audit |
| Eligible student | `eligible.student@cpms.local` | `DemoPass!2026` | Successful application and later outcome visibility |
| Ineligible student | `ineligible.student@cpms.local` | `DemoPass!2026` | CGPA/backlog rejection |
| Unverified student | `unverified.student@cpms.local` | `DemoPass!2026` | Verification gate |
| TechNova recruiter | `recruiter.technova@cpms.local` | `DemoPass!2026` | Assigned-drive applicant review |
| CloudSpan recruiter | `recruiter.cloudspan@cpms.local` | `DemoPass!2026` | Unassigned-drive denial test |

All data are synthetic and development-only. Change the passwords for any environment exposed beyond a local demonstration.

## 10 to 15 minute script

1. Sign in as the eligible student; show the dashboard and profile.
2. Change the eligible student's CGPA, show the verification reset, then sign in as the officer and verify the profile again.
3. As officer, open the FutureWorks draft, edit it if desired, then publish it. Create an interview schedule for TechNova.
4. As eligible student, open TechNova, show the successful eligibility checks, apply, then submit the same form again to show duplicate prevention.
5. Sign in as the ineligible student and show the precise server-side ineligibility reasons.
6. Sign in as TechNova recruiter, open assigned applicants, mark the eligible application under review, and submit Selected. Attempt a CloudSpan URL to show access denial.
7. Sign in as the student and show that the result is still pending. Sign in as officer, publish the proposal, then return to the student account to show the final result.
8. As officer, open Reports, filter it, export CSV, and show Audit.
9. Show `docs/diagrams`, `REQUIREMENTS_TRACEABILITY.md`, `TEST_EXECUTION_LOG.md`, and `SDG_MAPPING.md`.

## Screenshot capture

After starting the app and installing Playwright browsers, run:

```powershell
python scripts/capture_screenshots.py --base-url http://localhost:5000
```

The script only captures pages reached from the running application. It does not generate simulated screenshots. Complete the outcome transitions in the browser before capturing workflow-specific screens.
