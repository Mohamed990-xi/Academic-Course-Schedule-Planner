# Academic Course & Schedule Planner

**CSAI 203 — Introduction to Software Engineering | Fall 2026**

Zewail City of Science, Technology and Innovation

## Project Overview

The Academic Course & Schedule Planner is a web application that helps students plan their semesters, register for courses, track graduation progress, and review their academic records. Administrators manage academic data, registration periods, official grades, and student review requests.

This bonus-integrated snapshot extends the **Phase 5 baseline** with architecture refactoring, five new functional requirements, and a Flask Test Client integration/coverage suite. See the [architecture reference](BONUS_ARCHITECTURE_GUIDE.md) and [evolution guide](BONUS_EVOLUTION_GUIDE.md) for the design, MVC mapping, test procedures and use-case supplements. See the [coverage guide](BONUS_COVERAGE_GUIDE.md) for the automated coverage gate and CI evidence procedure.

## Features and Requirements

| SRS ID | Feature |
| --- | --- |
| FR-01–02 | Login, logout and role-based access |
| FR-03–04 | Course, section, capacity and prerequisite management |
| FR-05 | Official student grade management |
| FR-06 | Course catalog, search, filters and sorting |
| FR-07 | Credit-weighted semester GPA and CGPA |
| FR-08 | GPA prediction and comparison of two scenarios |
| FR-09 | Repeated-course handling and academic attempt history |
| FR-10 | Academic progress and graduation credit tracking |
| FR-11 | Course recommendations based on passed prerequisites |
| FR-12–13 | Create, save and edit semester plan drafts |
| FR-14–15 | Course registration and rule validation |
| FR-16 | Course dropping and seat release |
| FR-17 | Add/Drop period management |
| FR-18 | Weekly timetable and PDF export |
| FR-19 | Academic transcript and PDF export |
| FR-20 | Student review requests and administrator decisions |
| FR-21 | Persistent personal course favorites |
| FR-22 | Side-by-side comparison of saved semester drafts |
| FR-23 | Non-reserving full-section waitlist with queue position |
| FR-24 | In-app seat availability and review decision notifications |
| FR-25 | Filterable administrator enrollment report and CSV export |

All 25 functional areas are represented in the integrated implementation. See the limitations below for behavior requiring further review.

### Technology Stack

| Layer | Technologies |
| --- | --- |
| Backend | Python 3.10+, Flask, Flask Blueprints |
| Frontend | HTML, CSS, JavaScript, Jinja |
| Database | SQLite |
| PDF generation | ReportLab |
| Automated testing | pytest, pytest-cov |
| Deployment | Waitress, Docker |
| Continuous integration | GitHub Actions |

## Getting Started

### Prerequisites

- Python 3.10 or newer
- Git
- A current web browser (Chrome or Edge)
- Docker Desktop with a running Linux-container engine for containerized execution (optional for local execution)

### 1. Clone the repository

```powershell
git clone https://github.com/Mohamed990-xi/Academic-Course-Schedule-Planner.git
cd Academic-Course-Schedule-Planner
```

### 2. Local execution on Windows (PowerShell)

Run the following commands from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

$env:SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"

python -m database.seed
python -m pytest -q
python -m flask --app run run --port 5000
```

Open [http://127.0.0.1:5000/login](http://127.0.0.1:5000/login).

The seed command initializes a demonstration database. For optional sample historical grades to demonstrate GPA and graduation features, run this command before starting the server:

```powershell
python -m database.demo_progress
```

On Linux or macOS, use `source .venv/bin/activate` to activate the environment and `export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"` to set the secret key.

The default SQLite file is `instance/academic_planner.db`. Set `DATABASE_PATH` to use a separate database. Do not seed or reset a live database.

### 3. Demo accounts

| Role | Email | Password |
| --- | --- | --- |
| Student | student@example.com | Student123 |
| Administrator | admin@example.com | Admin123 |

For an optional second demo student and sample comparison drafts in a fresh demonstration database, run `python -m database.demo_evolution` before starting the server. See the evolution guide for login and test steps.

Choose the matching role on the login page. These are fictional demonstration credentials only; do not use them for a real deployment.

## Docker Deployment

To build and run the application in a Linux container from Windows PowerShell:

```powershell
docker build -t academic-planner:phase5 .

$secret = python -c "import secrets; print(secrets.token_hex(32))"

docker run -d --name academic-phase5 -p 127.0.0.1:5005:5000 -e SECRET_KEY="$secret" -e DEMO_DATA=1 academic-planner:phase5

docker ps
```

Open [http://127.0.0.1:5005/login](http://127.0.0.1:5005/login).

Run the smoke test against the container:

```powershell
python scripts/smoke_http.py http://127.0.0.1:5005
```

Stop and remove the demonstration container when finished:

```powershell
docker stop academic-phase5
docker rm academic-phase5
```

Waitress serves the Flask application inside the container. The container creates its SQLite database under `/data`. To retain data when recreating containers, mount a persistent volume at `/data` and ensure that the non-root application user can write to it. Use a strong environment-provided secret; disable demo users and data in any real deployment.

## System Architecture

The refactored application follows MVC with a service and repository layer:

```mermaid
flowchart LR
    A[Application Factory] --> C[Blueprints / Controllers]
    B[Browser] --> C
    C --> S[Services]
    C --> F[Repository Factory]
    S --> F
    F --> R[Domain Repositories]
    R --> U[Request-scoped connection]
    U --> Q[(SQLite)]
    S --> P[Credit Limit Strategy]
    S --> X[PDF Adapter]
    C --> V[Jinja Views]
    V --> C
    C --> B
```

- **Factory:** selects a development, testing or production profile and assembles the app-local dependencies.
- **Controllers:** handle requests, permissions, service calls and responses.
- **Models:** retain the previous function signatures as compatibility facades.
- **Services:** apply domain rules and coordinate repository transactions.
- **Repositories:** own SQL queries and writes; a UnitOfWork manages commit/rollback.
- **Strategy and Adapter:** isolate credit-limit policy and ReportLab exports.
- **Views:** reuse the original Jinja templates, CSS and JavaScript.

### Project Structure

```text
Academic-Course-Schedule-Planner/
├── app/
│   ├── __init__.py          # Application factory and Blueprint registration
│   ├── db.py                # SQLite connection and initialization
│   ├── controllers/         # Authentication, catalog, registration, admin,
│   │                        # planning, academic, timetable, grade, review, records
│   ├── models/              # Compatibility facade
│   ├── repositories/        # Data access and unit of work
│   ├── strategies/          # Credit-limit policies
│   ├── adapters/            # PDF exporter interface and implementation
│   ├── services/            # Business logic and validation
│   ├── templates/           # Student and administrator pages
│   └── static/              # CSS and JavaScript
├── database/
│   ├── schema.sql           # Fifteen relational tables
│   ├── seed.py              # Demonstration data
│   ├── demo_progress.py     # Optional academic history
│   └── demo_evolution.py    # Optional waitlist and plan fixtures
├── tests/                   # Automated test suite
├── scripts/
│   ├── smoke_http.py        # HTTP smoke verification
│   └── verify_performance.py
├── docs/                    # Development and verification documentation
├── .github/workflows/
│   └── phase5-ci.yml        # Automated tests and Docker verification
├── .env.example
├── .dockerignore
├── .gitignore
├── Dockerfile
├── config.py
├── requirements.txt
├── run.py                   # Local Flask entry point
└── serve.py                 # Waitress entry point
```

## Using the Application

### Student

1. Log in and browse the course catalog.
2. Create or edit a semester plan draft.
3. Register for available sections or drop active enrollments during the Add/Drop period.
4. View the weekly timetable and export a PDF.
5. Check academic progress and course recommendations.
6. Compare predicted GPA scenarios for a saved draft.
7. View the transcript, export it to PDF, or submit a review request.
8. Save favorite courses, compare saved plans, monitor full sections and review notifications.

Draft planning does not reserve seats. Official registration enforces the applicable academic and scheduling constraints.

### Administrator

1. Log in using an administrator account.
2. Manage courses, sections, prerequisites and registration windows.
3. Enter or correct official grades.
4. Configure program graduation credit requirements.
5. Review student requests and record approval or rejection with a comment.
6. View and filter enrollment reports, then export the selected aggregate records as CSV.

## Testing and Verification

Run the complete test suite:

```powershell
python -m pytest -q
```

Run the full test suite with enforced coverage for both controllers and repositories:

```powershell
python -m scripts.verify_coverage
```

The script measures statement coverage and requires at least 80% in each layer,
writes a terminal summary, and generates HTML, JSON and XML reports under
`coverage_reports/`. The source code and original tests are retained.

Run the performance benchmark from the repository root:

```powershell
python -m scripts.verify_performance
```

With the local application running on port 5000, open another terminal in the project folder and run:

```powershell
python scripts/smoke_http.py http://127.0.0.1:5000
```

| Verification | Recorded result |
| --- | --- |
| Automated pytest suite on original Phase 5 baseline | 62 passed |
| Bonus architecture reference test suite | 81 passed (62 baseline + 19 new) |
| Bonus evolution test suite | 102 passed (81 previous + 21 new) |
| Bonus coverage test suite | 117 passed (102 previous + 15 new) |
| Controllers / repositories statement coverage | 100.00% / 100.00% in the local pytest-cov run |
| Performance benchmark | 100/100 representative actions within 3 seconds |
| HTTP smoke test against a running Waitress server | Passed |
| Concurrent registration for the final available seat | One registration accepted; the other rejected |
| Usability | 5/5 participants, as reported by the team |
| Browser compatibility | Chrome and Edge on Windows, as reported by the team |

The performance script measures in-process HTTP requests using a temporary database. It does not measure browser rendering or network latency. The test suite uses isolated temporary databases.

### Continuous Integration

The [Academic Planner CI workflow](.github/workflows/phase5-ci.yml) runs on pushes and pull requests. It installs dependencies, runs pytest-cov with both 80% coverage gates, uploads reports, builds the Docker image, starts a container and runs HTTP smoke checks.

The architecture and evolution snapshots passed local automated tests, HTTP smoke and the original in-process benchmark. The final coverage extension passed 117 tests locally with both layer gates at 100% statement coverage. Consult the **Actions** tab for actual branch Docker and CI verification; those hosted results are not claimed here.

## Security and Data Integrity

- Password hashing and role-based access checks.
- CSRF-token validation for POST requests.
- Parameterized SQL queries and SQLite foreign key enforcement.
- Session-based ownership checks for private student records.
- Atomic enrollment, dropping and official-grade transactions.
- Validation of registration periods, prerequisites, course duplication, time conflicts, available seats and credit limits.

## Limitations and Assumptions

- The sample grade scale and program requirements must be confirmed against official institutional policy.
- Editing course credit hours can change historical GPA because academic calculations reference the current course data.
- Overlapping sections can be saved in a draft; official registration rejects schedule conflicts.
- The application uses SQLite and sample data. This baseline is not a production deployment.
- Repository/Factory refactoring and FR-21–25 are included. The waitlist does not reserve seats or enforce priority; notifications are in-app only. Coverage verification is included; full updated design/SRS documents and actual hosted coverage evidence remain separate deliverables.
- The latest final-main Docker and CI results should be checked before submission.

## Documentation

- [Bonus architecture guide](BONUS_ARCHITECTURE_GUIDE.md)
- [Bonus evolution guide](BONUS_EVOLUTION_GUIDE.md)
- [Bonus evolution testing record](docs/Bonus_Evolution_Testing.md)
- [Bonus coverage guide](BONUS_COVERAGE_GUIDE.md)
- [Bonus coverage testing record](docs/Bonus_Coverage_Testing.md)

- [Mohamed — Phase 5 module guide](MOHAMED_PHASE5_GUIDE.md)
- [Salma — Phase 5 module guide](SALMA_PHASE5_GUIDE.md)
- [Saeed — Phase 5 module guide](SAEED_PHASE5_GUIDE.md)
- [Administrator guide](ADMIN_GUIDE.md)
- [Mohamed — testing record](docs/Phase5_Mohamed_Testing.md)
- [Salma — testing record](docs/Phase5_Salma_Testing.md)
- [Saeed — testing record](docs/Phase5_Saeed_Testing.md)

These module guides preserve development history. The consolidated Phase 5 report provides the integration-level technical and testing reference.

## Team and Phase 5 Contributions

| Team member | Phase 5 scope |
| --- | --- |
| Mohamed Yassin | Core features, registration extensions, integration, Docker and CI; also covered Ahmed's assigned Phase 5 work |
| Salma Sobhy | Academic administration, grade management, repeat handling and student review requests |
| Saeed Mohamed | GPA, scenario forecasting and transcript features |
| Ahmed Mohamed | Official team member; no separate Phase 5 implementation contribution reported |

The official four-member roster is retained. Confirm actual contribution details against team work and repository history before submission.

**Instructor:** Dr. Mohamed Sami Rakha  
**Teaching Assistant:** Mohamed Nabil

This documentation describes the integrated baseline for course review. Review and validate the final submitted documentation, code and test results in accordance with the course's academic-integrity requirements.
