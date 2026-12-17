# Bonus Part 1 — Architecture refactoring reference

**Base:** Phase 5 commit `e1f48c5ba01e3b5a2e8a34c56f03344cf6e03525`  
**Target branch:** `bonus/architecture`

This reference change preserves routes, templates, CSS, JavaScript, database schema, seed data, and the 20 Phase 5 functional areas. It does not implement the five new requirements or the coverage bonus. Review the implementation, compare it against the SRS, and verify each change yourself according to the course's academic-integrity rules.

## Checklist

| Bonus item | Implementation | Rationale and trade-off |
| --- | --- | --- |
| 1A Blueprints | `app/controllers/__init__.py` centralizes registration of the ten existing domain Blueprints. | Preserves original modular routes and simplifies factory composition. Blueprints were already in Phase 5; this is a refinement, not a claim that they were newly introduced. |
| 1B Application Factory | `create_app(config_name, test_config, ...)` in `app/__init__.py`; three profiles in `config.py`. | Independent apps, injectable dependencies and isolated test databases. Extra configuration must be managed consistently. |
| 1C Repository | `app/repositories/` contains eleven domain repository classes and the transaction boundary. | SQL is isolated from runtime controllers, services and model compatibility functions. More classes add mapping and navigation overhead. |
| Supporting factory | `RepositoryFactory` assembles repositories with a shared connection provider. | Central construction and dependency injection; avoid a process-wide shared SQLite connection. This supporting factory does not earn a separate bonus mark. |
| 1D Strategy | `CreditLimitStrategy`, `StandardCreditLimit`, `ExtendedCreditLimit`. | Maintains the original 13/20 credit rule and allows policy extension without changing registration validation. Selection logic and additional classes must still be maintained. |
| 1D Adapter | `PdfExporter` interface and `ReportLabPdfAdapter` in `app/adapters/`. | Business services no longer import ReportLab directly; exporters can be substituted in tests. The adapter adds a translation/interface boundary. |

## Project structure

```text
app/
  __init__.py                # Application Factory
  db.py                      # request-scoped connection, schema-init CLI
  controllers/               # 10 domain Blueprints; register_blueprints()
  models/                    # legacy function API and authentication helpers
  repositories/
    base.py                  # BaseRepository and UnitOfWork
    errors.py                # StorageConflict
    factory.py               # RepositoryFactory and current app lookup
    academic_repository.py
    admin_repository.py
    course_repository.py
    enrollment_repository.py
    forecast_repository.py
    grade_repository.py
    plan_repository.py
    review_repository.py
    section_repository.py
    timetable_repository.py
    user_repository.py
  services/                  # rules, validation, orchestration; no SQL
  strategies/
    credit_limit.py
  adapters/
    pdf_adapter.py
    reportlab_timetable.py
    reportlab_transcript.py
  templates/                 # unchanged UI
  static/                    # unchanged UI
database/                    # schema and demo-data maintenance scripts
config.py                    # DevelopmentConfig, TestingConfig, ProductionConfig
run.py                       # local Flask entry point
serve.py                     # production profile, Waitress
tests/test_bonus_architecture.py
```

## Application Factory

```python
from app import create_app

development = create_app('development')
testing = create_app('testing')

# A production secret must be provided via configuration/environment.
# production = create_app('production')
```

The configuration profile is applied first, then fresh environment variables, then explicit overrides. Testing apps receive independent temporary database paths unless the test supplies a path. An app's RepositoryFactory and PdfExporter are stored in its own extensions dictionary. Existing tests using `create_app({...})` remain supported.

`run.py` uses the default development profile (or APP_CONFIG). `serve.py` explicitly selects production and requires SECRET_KEY. Set COOKIE_SECURE=1 when serving through HTTPS. Local Docker smoke tests use HTTP and leave that flag off.

## Detailed class diagram (architecture excerpt)

Mermaid renders on GitHub. This diagram shows actual class names; boxes stereotyped as modules represent the existing function-based Python modules, not fabricated classes. Incorporate the updated architecture and these relationships into your Phase 3 detailed UML class diagrams for the final bonus report.

```mermaid
classDiagram
    class AppFactoryModule {
        <<module>>
        +create_app(config_name, test_config)
        +register_request_hooks(app)
    }
    class Config
    class DevelopmentConfig
    class TestingConfig
    class ProductionConfig
    class RepositoryFactory {
        +academic
        +admin
        +course
        +enrollment
        +forecast
        +grade
        +plan
        +review
        +section
        +timetable
        +user
        +unit_of_work
    }
    class BaseRepository {
        +connection
    }
    class UnitOfWork {
        +transaction()
    }
    class EnrollmentRepository {
        +section_for_registration(section_id)
        +reserve_seat(section_id)
        +create_enrollment(student_id, section_id)
        +release_seat(section_id)
        +mark_dropped(student_id, enrollment_id)
        +registration_period(semester_id)
    }
    class PlanRepository {
        +get_draft(student_id, plan_id)
        +replace_items(plan_id, section_ids)
    }
    class GradeRepository {
        +official_attempts(student_id)
        +mark_completed(enrollment_id, grade)
    }
    class ForecastRepository {
        +forecast_draft(student_id, plan_id)
    }
    class AcademicRepository {
        +student_program(student_id)
        +course_requirements()
    }
    class AdminRepository {
        +rows(kind)
        +save(kind, values, ident)
    }
    class CourseRepository {
        +search_courses(q, credits, sort)
        +prerequisites(course_id)
    }
    class ReviewRepository {
        +student_requests(student_id)
        +save_decision(request_id, admin_id, status, comment)
    }
    class SectionRepository {
        +sections(course_id)
    }
    class TimetableRepository {
        +available_semesters()
    }
    class UserRepository {
        +find_user_by_email(email, role)
    }
    class RegistrationServiceModule {
        <<module>>
        +register(student_id, section_id)
        +drop_enrollment(student_id, enrollment_id)
    }
    class ValidationServiceModule {
        <<module>>
        +validate(student_id, section)
    }
    class CreditLimitStrategy {
        <<abstract>>
        +maximum_credits()
    }
    class StandardCreditLimit
    class ExtendedCreditLimit
    class PdfExporter {
        <<abstract>>
        +export_timetable(timetable)
        +export_transcript(transcript)
    }
    class ReportLabPdfAdapter
    class PdfServiceModules {
        <<module>>
        +timetable_pdf(timetable)
        +transcript_pdf(data)
    }
    class ConnectionAccess {
        <<module>>
        +get_db()
        +close_db()
    }
    Config <|-- DevelopmentConfig
    Config <|-- TestingConfig
    Config <|-- ProductionConfig
    AppFactoryModule ..> Config
    AppFactoryModule ..> RepositoryFactory : creates
    AppFactoryModule ..> ReportLabPdfAdapter : default adapter
    RepositoryFactory *-- UnitOfWork
    RepositoryFactory *-- EnrollmentRepository
    RepositoryFactory *-- PlanRepository
    RepositoryFactory *-- GradeRepository
    RepositoryFactory *-- ForecastRepository
    RepositoryFactory *-- AcademicRepository
    RepositoryFactory *-- AdminRepository
    RepositoryFactory *-- CourseRepository
    RepositoryFactory *-- ReviewRepository
    RepositoryFactory *-- SectionRepository
    RepositoryFactory *-- TimetableRepository
    RepositoryFactory *-- UserRepository
    BaseRepository <|-- UnitOfWork
    BaseRepository <|-- EnrollmentRepository
    BaseRepository <|-- PlanRepository
    BaseRepository <|-- GradeRepository
    BaseRepository <|-- ForecastRepository
    BaseRepository <|-- AcademicRepository
    BaseRepository <|-- AdminRepository
    BaseRepository <|-- CourseRepository
    BaseRepository <|-- ReviewRepository
    BaseRepository <|-- SectionRepository
    BaseRepository <|-- TimetableRepository
    BaseRepository <|-- UserRepository
    ForecastRepository --> PlanRepository
    BaseRepository ..> ConnectionAccess : lazy provider
    RegistrationServiceModule ..> RepositoryFactory
    RegistrationServiceModule ..> ValidationServiceModule
    ValidationServiceModule ..> RepositoryFactory
    ValidationServiceModule ..> CreditLimitStrategy
    CreditLimitStrategy <|-- StandardCreditLimit
    CreditLimitStrategy <|-- ExtendedCreditLimit
    PdfServiceModules ..> PdfExporter
    PdfExporter <|-- ReportLabPdfAdapter
```

## Sequence: student registration after refactoring

```mermaid
sequenceDiagram
    actor Student
    participant C as Registration Blueprint
    participant S as registration_service.register
    participant F as RepositoryFactory
    participant U as UnitOfWork
    participant E as EnrollmentRepository
    participant V as validation_service.validate
    participant P as CreditLimitStrategy
    participant DB as SQLite (request connection)
    Student->>C: POST /registration/section_id
    Note over C: session role and CSRF checks
    C->>S: register(user_id, section_id)
    S->>F: repositories()
    F-->>S: app-local factory
    S->>U: transaction()
    U->>DB: BEGIN IMMEDIATE
    S->>E: section_for_registration(section_id)
    E->>DB: SELECT section + credits
    DB-->>E: section
    E-->>S: section
    S->>V: validate(user_id, section)
    V->>F: query repositories (period, prerequisites, attempts)
    V->>P: select credit limit by CGPA
    P-->>V: maximum_credits() = 13 or 20
    V-->>S: errors or empty list
    alt validation succeeds and seat available
        S->>E: reserve_seat(section_id)
        E->>DB: conditional capacity UPDATE
        S->>E: create_enrollment(user_id, section_id)
        E->>DB: INSERT enrollment
        S->>U: exit transaction
        U->>DB: COMMIT
        S-->>C: success
    else validation or write fails
        S->>U: raise rejection/error
        U->>DB: ROLLBACK
        S-->>C: rejection (rule failure)
    end
    C-->>Student: redirect with flash message
```

An unexpected database exception is re-raised after rollback; only business-rule rejection returns an error list.

## Sequence: PDF export through adapter

```mermaid
sequenceDiagram
    actor Student
    participant C as Records or Timetable Blueprint
    participant S as Academic service
    participant R as RepositoryFactory
    participant A as PdfExporter (ReportLabPdfAdapter)
    participant L as ReportLab renderer
    Student->>C: GET transcript.pdf or timetable.pdf
    C->>S: owned transcript / timetable data
    S->>R: read student records
    R-->>S: academic data
    C->>S: transcript_pdf(data) / timetable_pdf(data)
    S->>A: export_transcript / export_timetable
    A->>L: render document
    L-->>A: BytesIO PDF
    A-->>S: PDF stream
    S-->>C: PDF stream
    C-->>Student: file download (private, no-store)
```

## Key implementation decisions

- Repositories receive a lazy connection provider, not one open global SQLite connection. All repository calls during a Flask application context use the same connection, with automatic teardown.
- SQL operations in request paths live in the repository layer. The schema CLI, seed scripts and startup schema initialization remain explicit infrastructure/maintenance operations.
- UnitOfWork begins an immediate transaction, commits on success and rolls back on exceptions. StorageConflict translates constraint failures while retaining the old SQLite exception subtype for compatibility.
- Original model functions delegate to repositories, maintaining compatibility for existing callers. Controllers and services now call the typed domain repositories directly.
- The registration exception is used internally for business rejection and rollback; the original list-of-errors interface remains.
- Strategy selects the existing policies using CGPA; no new grading or registration rules are introduced.
- The adapter exposes two export methods and preserves the PDF layouts.
- Previously documented Phase 5 historical-credit and overlapping-draft limitations are retained. The bonus architecture refactor does not claim to fix them.

## Test and review commands

```powershell
python -m pytest tests/test_bonus_architecture.py -v
python -m pytest -q
python -m scripts.verify_performance
python -m flask --app run routes
```

For the HTTP smoke test, start the application with a demo database in one terminal, then use another:

```powershell
python scripts/smoke_http.py http://127.0.0.1:5000
```

Docker and CI should be checked on the actual target branch. The separate coverage bonus requires pytest-cov and at least 80% coverage across controllers and repositories. Those thresholds are not claimed here.

## Discussion preparation

1. Why does the application factory create two testing apps with different databases?
2. Why are all repositories given the same connection provider?
3. Why should seat reservation and creation of an enrollment be in one transaction?
4. What is the difference between the Repository Pattern and the Repository Factory?
5. How can the Strategy be replaced without changing registration validation?
6. Why are the original functions in app/models still present?
7. How does the adapter prevent a service from depending directly on ReportLab?
8. Why is a process-wide SQLite connection not appropriate for threaded Waitress?

## Verification result

Local reference result: **81 tests passed**, including 19 new focused tests. In-process benchmark: 100/100. Production-profile Waitress HTTP smoke: passed. See [the testing record](docs/Bonus_Architecture_Testing.md).
