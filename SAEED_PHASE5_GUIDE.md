# Phase 5 — GPA, Prediction and Transcript module

Base: Phase 5 after Salma integration, archived commit
`d3f0c9c63497219367cfa8a86761b8bdf651db85`. This ZIP is a full
source snapshot for testing, not a Git repository. No existing database,
virtual environment or secret is bundled. The original team documents
and the previous functionality are retained.

## Functional scope

- FR-07: credit-weighted semester GPA and cumulative GPA; student dashboard
  displays the last graded semester; transcript presents GPA per semester.
- FR-08: compare two hypothetical grade scenarios based on an owned saved
  semester plan. No official grade, enrollment or plan is written.
- FR-19: student transcript grouped by semester, including repeat attempts,
  semester filtering and printable PDF export.

## Architecture and code walkthrough

The existing MVC architecture and Flask blueprints are retained.

| File | Responsibility |
|---|---|
| app/models/forecast.py | Read an owned saved semester draft with its courses. |
| app/models/grade.py | Official attempts and transcript student identity. |
| app/services/gpa_service.py | Recognize grades, calculate weighted GPA and latest-grade CGPA. |
| app/services/forecast_service.py | Build the forecast context, calculate and compare scenarios without writes. |
| app/services/transcript_service.py | Group recorded attempts by academic semester and calculate summaries. |
| app/services/transcript_pdf.py | Render the transcript data as a PDF. |
| app/controllers/records_controller.py | Handle student-only routes, validate input and return HTML or PDF. |
| app/controllers/auth_controller.py | Include latest graded semester GPA on the student dashboard. |
| app/templates/academic/prediction.html | Saved plan selection, two scenarios and comparison results. |
| app/templates/academic/transcript.html | Academic history, period filter and download. |
| app/templates/base.html, dashboard.html, planner/ | Navigation and access to the module. |
| app/static/css/style.css | Styles scoped to the new screens, matching the existing portal. |
| app/__init__.py | Register the records blueprint. |
| tests/test_saeed_phase5.py | Automated regression and feature tests. |
| scripts/smoke_http.py | HTTP verification of the student routes and PDF. |
| scripts/verify_performance.py | Integrated in-process timing checks. |

Request flow: browser -> records blueprint -> services -> models -> SQLite.
The controller validates identifiers, role and submitted grades, while the
services own the academic logic. The HTML templates only present its output.

### GPA rules

GPA = sum(grade points * course credits) / sum(graded course credits).
An F has zero points but its credits count in the denominator. A missing
grade does not enter that denominator. CGPA uses the latest official graded
attempt for each course; older attempts remain visible in the transcript and
their historical term GPA. An empty graded history is displayed as N/A.
The existing sample 4.0 grading scale is preserved and should be checked
against the university's real policy before production use.

### Forecast rules

Use the selected student's saved draft. Official grades in the selected
semester are held fixed. Expected grades are supplied only for the remaining
planned courses. The predicted CGPA uses academic history through that
semester, ignoring future-semester history. An expected grade on a repeated
course replaces that course's earlier grade for the predicted CGPA, not the
actual CGPA. Neither scenario persists. The current official CGPA may include
later terms if forecasting a historical semester. No institutional approval
or registration eligibility is implied by a GPA estimate.

### Transcript rules

All recorded attempts are displayed, including active and dropped attempts
without official grade points. Only recognized official grades enter GPA.
The period filter limits displayed records; the current overall CGPA remains
the current overall value. The same dataset powers PDF export. An academic
transcript is a student-only view, not a certified university document.

## Test independently on Windows

Extract into a new folder, e.g. E:\Desktop\Phase5_Saeed_Test.
Open that folder in VS Code (the directory containing run.py).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m database.seed
python -m database.demo_progress
python -m pytest -q
python -m flask --app run run --port 5004
```

Open http://127.0.0.1:5004/login.
Demo accounts: student@example.com / Student123 and
admin@example.com / Admin123. These are sample credentials only.

## Manual demo

1. Seed a fresh demonstration database with the two commands above.
2. Log in as the student. Visit Transcript. The prior graded history should
   include CSAI101 (A, 3 credits) and MATH101 (B, 4 credits). The GPA is
   (12 + 12) / 7 = 3.43.
3. Open Semester Planner. Choose the current semester. Select CSAI203 and
   MATH102 (3 credits each), then use Save Draft.
4. Open GPA Prediction and select that draft. Submit A/A in scenario A and
   B/B in scenario B. Expected results: semester GPA 4.00 and 3.00;
   projected CGPA 3.69 and 3.23 respectively. Current official CGPA stays
   3.43. These results assume only the two initial demonstration grades.
5. Open Transcript, filter the prior semester, download the PDF and verify
   the two grades and displayed summaries. Remove the filter.
6. Register for CSAI101 again (if available and allowed by the demo rules),
   then use the admin grade screen to record the new official grade. Verify
   that both attempts remain visible, the most recent grade controls CGPA,
   and the earlier term GPA does not change.
7. Check old dashboard, catalogue, registration, recommendations, timetable,
   planner and admin screens. Check that the admin cannot access student
   transcript or GPA prediction routes.

For integrated checks, stop the Flask server with Ctrl+C if necessary.

```powershell
python -m pytest -q
python -m scripts.verify_performance
```

For the running Flask server (from a separate terminal):

```powershell
python scripts/smoke_http.py http://127.0.0.1:5004
```

This smoke script expects demonstration accounts and courses.

## Git integration

Start from a clean clone of the latest merged main. The feature branch name
recommended here is `phase5/saeed-gpa-transcript`. Verify the main base before
copying. Copy only the paths listed in SAEED_CHANGED_FILES.txt from the tested
folder into the actual clone. Do not overwrite .git, .venv, instance or .env.
Set Git author identity to the actual contributor and use an authorized
GitHub account. Run tests again, review `git diff --stat` and
`git diff --cached --stat` after staging, commit, push, open a pull request,
and require a successful CI run before merging.

The Dockerfile and workflow are unchanged from the previous working main.
The amended smoke and automated test scripts are included in that workflow.
Docker Desktop/hosted GitHub Actions and real Windows browser testing must
be verified on the team's environment. See docs/Phase5_Saeed_Testing.md.

The Repository/Repository Factory refactor is intentionally deferred to a
separate bonus branch. This is a reference implementation to review,
understand, verify and accurately attribute before course submission.
