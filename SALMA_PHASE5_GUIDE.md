# Salma's Phase 5 module

Baseline: merged Mohamed branch, main commit
`e5124e440b53edc0f25e703b2b76081d2c917bc5`.

Intended development branch: `phase5/salma-academic-management`.
This reference implementation extends the existing MVC application; it is
not a separate project or a final submission. Review and adapt the code
according to the course's academic-integrity instructions. Use the actual
contributor's Git identity.

## Scope

- FR-05 Student Grade Management: an administrator enters or corrects
  official grades on existing enrollments.
- FR-09 Repeated Course Handling: separate attempts remain in original
  semesters; only the latest recognized grade contributes to CGPA.
- FR-20 Academic Review Requests: students submit and track requests;
  administrators approve or reject a pending request with a comment.
- UC-15 Graduation Credit Requirements: the administrator updates an
  existing academic program's required credits.
- Existing Mohamed features and CI startup fix are preserved.

## Running a disposable test copy

From the extracted folder, in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m database.seed
python -m database.demo_progress
python -m pytest -q
python -m flask --app run run --port 5003
```

Open http://127.0.0.1:5003. The demo_history command is optional, and should
only be used on a disposable demonstration database. It initializes past
passing attempts (7 earned credits on a fresh database) so repeat handling
can be demonstrated. It does not overwrite an existing grade.

Demo accounts:
- Student: student@example.com / Student123
- Administrator: admin@example.com / Admin123

## Manual acceptance checks

1. Log in as the student and register CSAI101 in the current semester.
2. Go to Review Requests, select Grade review, enter a reason and submit.
   Confirm the request's status is Pending.
3. Log out. Sign in as Administrator and open Grade Management. Select the
   demo student and the current semester. Record a lower grade (for example
   C) for the active CSAI101 attempt. The status becomes Completed.
4. If the optional demo history was initialized, clear semester filtering.
   The older CSAI101 grade is still visible, and only the new grade is marked
   Latest grade for CGPA. On a new demo database the earned-credit total
   remains seven because the repeat is not counted twice.
5. Correct the grade and confirm an already completed attempt does not
   decrement the section's seat count a second time.
6. Open Review Requests as Administrator. Review the student's request,
   enter a comment, and choose Approve or Reject. Once decided, the request
   cannot be decided again. Approval records a decision only; it does not
   authorize registration or modify an official grade.
7. Open Graduation Requirements, edit the demo program's 140 credits to
   135 (only in the test database), and save.
8. Log in again as Student, verify the request status and comment, and
   check that Dashboard CGPA and Academic Progress reflect changed records.
9. Confirm student accounts cannot access /admin/grades, /admin/requests,
   or /admin/graduation.

When an old seed database has an expired Add/Drop period, update it through
the existing Add/Drop Periods administrator page instead of deleting data.

## MVC and domain logic

- app/models/grade.py reads grade history, programs and enrollment records.
- app/services/grade_service.py validates grade values against the same
  POINTS scale used by the GPA helper. It records grades atomically.
  Completing an Active enrollment releases one active registration seat;
  correcting a Completed record changes the grade only. Dropped attempts
  cannot be graded. The database's existing schema is sufficient.
- app/services/gpa_service.py still exports POINTS, latest_grades and cgpa.
  The official_attempts(student_id) query returns all graded attempts in
  chronological semester order, including repeats. It is intended as the
  shared data interface for Saeed's semester GPA, prediction and transcript.
  The latest grade is selected even if it is F. Previously earned credits
  are counted once under the existing Mohamed policy.
- app/services/validation_service.py also rejects a second registration
  for a course already completed in the same semester. Retaking a course
  in a later semester remains allowed subject to existing registration rules.
- app/controllers/grade_controller.py requires an admin role for all actions.
- app/models/review.py and app/services/review_service.py use the existing
  ReviewRequests table. Student requests are filtered by the session ID.
  The administrator decision is an atomic conditional update on Pending
  records and cannot alter enrollments or grades.
- app/controllers/review_controller.py protects student/admin pages and
  uses the global CSRF protection on POST.
- app/templates/admin and app/templates/academic provide the forms and
  tables with the existing navy/teal design.

Design choices to confirm: the SRS does not define exact review categories
or maximum text lengths, so four academic categories and a 1000-character
reason/comment limit are used. The inherited grade scale must still be
confirmed with the university. Grades can be entered for an existing
active attempt during a demonstration; no new semester completion deadline
was invented. Seat count means current active enrollments.

## Git and CI integration

Create a fresh branch from the merged Mohamed baseline. Copy only the
files listed in SALMA_CHANGED_FILES.txt into the cloned Git working tree
after checking its commit and clean status. Never copy the local instance
database or virtual environment. The shared app registration, base
template, dashboard, GPA helper, validation and CSS must be kept consistent
when Saeed's work is merged.

The existing Dockerfile and GitHub Actions workflow are unchanged. The
HTTP smoke script was expanded to check the new student and admin routes
while retaining the container startup retry fix.

After reviewing and testing, stage the changed-file list, commit using
the actual contributor's account, push, wait for the GitHub Actions
checks, and open a PR into main. Keep the branch after the merge.

The final team delivery is still pending Saeed's FR-07, FR-08 and FR-19,
full end-user NFR evidence, final documentation and the final integrated
Docker/CI verification. No bonus work is included.
