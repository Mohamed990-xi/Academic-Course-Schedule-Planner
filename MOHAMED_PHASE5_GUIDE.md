# Mohamed's Phase 5 module — implementation and verification guide

Base: Phase 4 archive commit `2ad8de44c25e9c2d71eb86c51f921f2f491b11ad`.
Intended branch: `phase5/mohamed-core`. No bonus changes are included.

This is a reference implementation for review and adaptation. The course
requires students to understand and produce their own submitted work.
Review the code, explain each function, and document actual contributions.

## Scope

| Requirement | Where implemented |
| --- | --- |
| FR-10 Academic progress | academic model/service/controller, progress template |
| FR-11 Recommendations | academic service/controller, recommendations template |
| FR-16 Course dropping | registration service/controller, enrollment model, registration template |
| FR-18 Weekly timetable & PDF | timetable model/service/controller, timetable template |
| FR-17 Drop-period enforcement | registration service |
| Testing | tests/test_mohamed_phase5.py |
| Deployment | Dockerfile, serve.py, .dockerignore, .env.example |
| CI | .github/workflows/phase5-ci.yml |

The existing schema, GPA helper, admin and semester-plan modules are retained.
Salma's FR-05/09/20 and Saeed's FR-07/08/19 remain their responsibility.
The final team report and full NFR verification require the integrated project.

## Run a clean extracted copy on Windows PowerShell

Open the extracted folder containing run.py. Use a new VS Code window.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m database.seed
python -m pytest -q
python -m flask --app run run --port 5001
```

Open http://127.0.0.1:5001 and log in as a seed student
(student@example.com / Student123). For admin use admin@example.com /
Admin123. These are intentionally public local demonstration credentials,
not real accounts.

### Optional historical data for the new pages

The Phase 4 seed has no official grades, so the progress page legitimately
starts at 0 credits. On a disposable demonstration database only, stop the
server and run:

```powershell
python -m database.demo_progress
```

It adds two historical passing attempts for the demo student if those courses
have no existing attempts. It does not create any active enrollment or change
existing grades. On a fresh database this produces 7 earned credits and
makes Software Engineering eligible. Register Software Engineering and
Linear Algebra to see the weekly timetable. Return to Course Registration,
drop a course and confirm the timetable updates and its seat is released.

An older database may contain an expired registration period. Use the
existing administrator Add/Drop Periods page to set valid dates. Do not
delete your database just to reset dates.

## How the code works

### FR-16

The controller accepts a POST with CSRF protection, takes the student ID
from the authenticated session, and calls drop_enrollment in
registration_service.py. BEGIN IMMEDIATE serializes writes in SQLite.
The selected record must be an active enrollment belonging to the student
and its semester must be inside the Add/Drop window. Updating its status
to Dropped and decrementing enrolled_count are one transaction. A failure
rolls back both operations. A dropped attempt is retained rather than deleted.

### FR-10 and FR-11

The academic model retrieves the student's program, completed attempts,
catalog courses and prerequisites. The service computes distinct passed
courses, totals their credits, subtracts those credits from the program's
graduation requirement, caps displayed progress at 100%, and checks
recommendations against the set of passed course IDs. The controllers
render the corresponding pages without accepting another student's ID.

Decision to check with the team: a successfully completed course retains
its earned credits/prerequisite eligibility even if a later repeat fails.
The SRS explicitly applies latest-attempt replacement to CGPA, which is
left unchanged. The registration validator uses the same passed-course
policy as recommendations so those features agree. The 4.0 grade scale
remains the existing demonstration scale, pending institutional confirmation.

### FR-18

The schedule is restricted to active sections for the logged-in student,
filtered by semester. By default it chooses the latest semester containing
active registrations (otherwise the latest semester). The rows are grouped
by class start time and the cells by weekday; each cell shows the full
meeting time. The PDF uses the same data through ReportLab and is generated
in memory. Historical, dropped and other students' sections do not appear.

## NFR verification

```powershell
python -m pytest -q
python -m scripts.verify_performance
```

The benchmark uses a temporary database and measures 100 in-process HTTP
actions. It is a development check, not a substitute for timing the
100 representative end-user actions on the demonstration computer.
Collect the actual results on that computer for the final report.

Final report evidence still needed:
- Test the full integrated application, including both other modules.
- Record 100 representative end-user actions (95 or more within 3 seconds).
- Run five real users through login, course search and draft plan saving;
  at least four must complete the workflow without assistance.
- Verify representative workflows in Chrome AND Edge on Windows.
- Supplement the automated security and concurrency tests with manual evidence.
- Capture a successful GitHub Actions run, including image build and smoke check.

## Docker (local demo)

Install and start Docker Desktop first. From the project root:

```powershell
docker build -t academic-planner:phase5 .
$secret = python -c "import secrets; print(secrets.token_hex(32))"
docker run --rm --name academic-planner -p 127.0.0.1:5001:5000 -e "SECRET_KEY=$secret" -e DEMO_DATA=1 -v academic_planner_data:/data academic-planner:phase5
```

Keep the same secret for persistent sessions across restarts when appropriate.
The named volume preserves SQLite data. The container binds Waitress to port
5000, and the host command maps it to local port 5001. Stop with Ctrl+C.
DEMO_DATA=1 explicitly creates demo accounts (do not use in a public
deployment). Without this flag the server initializes the schema only.
The sample local setup uses HTTP; production use requires separate
authentication provisioning and appropriate HTTPS/security configuration.

From another terminal:

```powershell
python scripts/smoke_http.py http://127.0.0.1:5001
```

GitHub Actions runs on every push and pull request. It runs pytest, builds
the Docker image, starts a temporary container, checks real HTTP routes and
PDF download, then removes the container. The local environment used to
prepare this reference had no Docker engine; the actual Docker build/run and
the GitHub-hosted workflow are not yet verified.

## Integrate with your existing branch

Verify that your worktree is clean and that you are on phase5/mohamed-core.
Back up any local changes before copying. Copy only the changed files listed
in MOHAMED_CHANGED_FILES.txt from the extracted ZIP to the cloned repo.
Do not copy .venv, instance, archives, or a .git directory.

After reviewing and adapting the changes, rerun tests before staging.
Review the diff using git --no-pager diff and git --no-pager diff --cached.
Commit with an accurate message reflecting the work actually performed.
Push the existing branch and review the CI run before opening a PR.

The shared app/__init__.py, base.html, dashboard.html, CSS, requirements,
validation service and config need a careful merge when the other modules
are integrated. Do not replace teammates' newer versions with this archive.
