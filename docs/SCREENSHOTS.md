# Screenshot Capture Checklist

The `screenshots/` directory intentionally contains no fabricated images. After launching the application and completing the real workflow in `DEMO_GUIDE.md`, capture the actual browser pages using the following names.

| File | Live state to capture |
| --- | --- |
| `01-login-page.png` | Login form |
| `02-student-dashboard.png` | Eligible student dashboard |
| `03-student-profile.png` | Student profile form |
| `04-recruitment-drives.png` | Student drive list |
| `05-eligibility-details.png` | Eligible student drive detail |
| `06-successful-application.png` | Post-apply confirmation/application list |
| `07-ineligible-application.png` | Ineligible student drive detail with reasons |
| `08-duplicate-application-prevention.png` | Duplicate-application warning |
| `09-student-application-tracking.png` | Student applications page |
| `10-placement-officer-dashboard.png` | Officer dashboard |
| `11-student-verification.png` | Officer student verification list |
| `12-create-recruitment-drive.png` | Officer new-drive form |
| `13-published-recruitment-drive.png` | Officer drive list after publish |
| `14-interview-scheduling.png` | Interview schedule form or populated student application |
| `15-recruiter-dashboard.png` | Assigned recruiter dashboard |
| `16-recruiter-applicant-review.png` | Authorized applicant list |
| `17-proposed-recruitment-outcome.png` | Recruiter proposal confirmation/state |
| `18-officer-outcome-publication.png` | Officer outcomes publication page |
| `19-student-published-result.png` | Student tracking page after officer publish |
| `20-placement-reports.png` | Officer published-outcome report |
| `21-audit-logs.png` | Officer audit log |
| `22-sdg-mapping.png` | SDG page |
| `23-test-execution-results.png` | Actual terminal or CI report after pytest execution |

Capture only after the relevant live state exists. The browser Playwright smoke test and manual procedure in `DEMO_GUIDE.md` are reproducible starting points.
