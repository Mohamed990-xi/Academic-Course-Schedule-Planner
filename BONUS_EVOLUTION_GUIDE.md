# Bonus Part 2 — Requirements Evolution

## Scope and baseline

The input is the architecture-refactored Phase 5 snapshot (commit
`4332b8841226400ebd3520f4b28f82da4363a330` from the supplied archive).
The 20 existing functional requirements and 10 Blueprints are retained.
FR-21 through FR-25 are additive changes. The prior SRS, design and reports
are kept intact. This guide is a technical supplement, not the final
full SRS v2.0 or Design v2.0 documents.

## Requirements and MVC traceability

| ID | Proposed requirement statement | Controller | Service | Repository/data | View |
|---|---|---|---|---|---|
| FR-21 | A student shall be able to save, view and remove courses from a persistent personal favorites list. | course_controller | favorite_service | FavoriteRepository, Courses, CourseFavorites | courses.html, evolution/favorites.html |
| FR-22 | A student shall be able to compare any two distinct saved drafts that belong to that student, including credits, courses and schedule overlaps, without changing the drafts. | plan_controller | comparison_service | PlanRepository, SemesterPlans, PlanItems, Sections, Courses | evolution/compare.html |
| FR-23 | A student shall be able to join and leave a full-section waitlist during the registration period and see the current queue position and seats available. | registration_controller | waitlist_service | WaitlistRepository, EnrollmentRepository, SectionWaitlist | registration.html, evolution/waitlist.html |
| FR-24 | A student shall receive in-app notifications when a monitored section becomes available during Add/Drop or their review request is decided, and shall be able to mark notifications as read. | academic_controller, registration_controller, admin/grade/review controllers | notification_service, registration_service, admin_service, grade_service, review_service | NotificationRepository, WaitlistRepository, ReviewRepository, Notifications | evolution/notifications.html |
| FR-25 | An administrator shall be able to view enrollment and capacity summaries, filter by semester and course, and export the filtered section data to CSV. | admin_controller | report_service | ReportRepository, Sections, Courses, Semesters, Enrollments, SectionWaitlist | evolution/enrollment_report.html |

### Acceptance rules and scope decisions

- FR-21: duplicate saves are idempotent; another student's list is not exposed;
  removing a favorite does not change a plan or registration.
- FR-22: both drafts must belong to the current student. Credits count unique
  courses, not duplicate selections. Overlap means intersecting meeting times
  on the same weekday; adjacent meetings are not conflicts. Plans may belong
  to different terms and are compared independently. Comparison is read-only.
- FR-23: requires an existing full section and an open Add/Drop period.
  Duplicate entries and an existing Active/Completed course attempt in the same
  term are rejected. Queue order uses insertion ID. A student can leave their
  own entry; official registration removes the student's waitlist entries for
  that course and term. There is no priority enforcement or automatic enrollment.
  Canceling an entry is allowed even when the registration period closes.
- FR-24: full-to-available events after a drop, active grade completion or an
  admin capacity increase generate notifications for the waitlisted students.
  Review decisions notify only the request owner. Writes occur in the same
  unit of work as the underlying event. Alerts do not promise seats; normal
  prerequisites, credit limits, conflicts, capacity and period checks still apply.
  Notifications are in-app only, not email/push. Reopening a registration period
  alone does not issue an alert. Previously read alerts are retained.
- FR-25: the report uses stored occupied seats, counts of Active/Completed/Dropped
  attempts, and current waitlist rows per section. Summary utilization is
  occupied divided by total capacity. Empty results return zero totals.
  CSV is UTF-8 with BOM and formula-prefix escaping; it excludes student names
  and IDs. Both the page and CSV require the administrator role.

## Routes

| Method | URL | Purpose |
|---|---|---|
| GET | /student/favorites | Personal list |
| POST | /student/favorites/{course_id}/add | Save course |
| POST | /student/favorites/{course_id}/remove | Remove course |
| GET | /student/planner/compare?first=1&second=2 | Compare saved drafts |
| GET | /student/waitlist | Current queue entries |
| POST | /student/waitlist/{section_id}/join | Join full section |
| POST | /student/waitlist/{section_id}/cancel | Leave section |
| GET | /student/notifications | Private inbox |
| POST | /student/notifications/{notification_id}/read | Mark one as read |
| POST | /student/notifications/read-all | Mark all as read |
| GET | /admin/enrollment-report | Filterable report |
| GET | /admin/enrollment-report.csv | CSV export |

All added write routes use the existing session CSRF guard. Student identity
comes from the authenticated session, not request form fields.

## Database evolution

The schema adds three tables using CREATE TABLE IF NOT EXISTS:
- CourseFavorites: student_id + course_id form a composite primary key.
- SectionWaitlist: waitlist_id is the insertion-order identifier, with
  a unique (student_id, section_id) constraint and section-order index.
- Notifications: notification_id, student_id, category, message, is_read,
  created_at, and a student/order index.

No destructive schema rewrite is necessary. On a backup or demonstration
database, `python -m flask --app run init-db` runs the additive schema.
`python -m database.seed` also initializes the schema and demo data.
Don't seed a live database.

## Design patterns used in the new features

- **Repository:** each new data domain has a repository class; SQL remains
  in the repository layer except database setup.
- **Repository Factory:** the existing app-local factory constructs all
  repositories with the same lazy connection provider. Controllers and services
  obtain these through `repositories()`.
- **Unit of Work:** enrollment or review changes and related notification
  creation share one BEGIN IMMEDIATE/commit/rollback transaction. The helper
  notification service never independently commits.
- **MVC:** controllers enforce permissions and direct request flow, services
  implement the use cases, repositories provide data access, Jinja views
  display the results. Existing strategy and PDF adapter remain unchanged.

## Draft use case specifications for SRS v2.0

The following are proposed specifications for team review and inclusion in the
complete updated SRS. All new use cases inherit authenticated role access.

| Field | UC-21 Manage favorites |
|---|---|
| Actor | Student |
| Trigger | Select Save course or Remove from personal favorites |
| Preconditions | Authenticated student; course exists for save |
| Main flow | Browse catalog; save course; application checks course and student identity; adds record if absent; displays favorites; student may remove course |
| Alternate flows | Already saved: no duplicate; missing course: error; unauthenticated/incorrect role: access denied or redirected |
| Postconditions | Personal favorite list updated; plans and enrollment unchanged |

| Field | UC-22 Compare plans |
|---|---|
| Actor | Student |
| Trigger | Open Compare Plans and select two drafts |
| Preconditions | Two different owned drafts exist |
| Main flow | Load drafts and sections; calculate credits and overlaps per draft; identify common and exclusive courses; render side-by-side results |
| Alternate flows | Same draft: validation error; missing/unowned draft: 404; fewer than two drafts: prompt to create more |
| Postconditions | Comparison displayed; no stored plan changed |

| Field | UC-23 Monitor a full section |
|---|---|
| Actor | Student |
| Trigger | Join waitlist for full section |
| Preconditions | Authenticated student; Add/Drop open; section full; no existing active/completed attempt for that course in the term |
| Main flow | Validate section and period; add unique entry transactionally; show queue position; student may cancel or attempt normal registration after availability changes |
| Alternate flows | Available seat: advise normal registration; duplicate, closed period or already attempted course: error; cancellation not owned: no deletion |
| Postconditions | Waitlist saved or canceled; occupied-seat count unchanged by joining/canceling |

| Field | UC-24 View notifications |
|---|---|
| Actor | Student; administrator or enrollment operation initiates event |
| Trigger | Full-to-available transition or review decision |
| Preconditions | Relevant waitlist entries or a decided request |
| Main flow | Locate event recipients; insert notification within event transaction; student opens inbox; mark individual/all as read |
| Alternate flows | Roll back event and notification on storage failure; no eligible recipient: no alert; unowned notification: 404 |
| Postconditions | Event and alerts committed atomically; student's read status updated separately |

| Field | UC-25 Generate enrollment report |
|---|---|
| Actor | Administrator |
| Trigger | Open Enrollment Reports |
| Preconditions | Authenticated administrator |
| Main flow | Select optional semester/course; fetch aggregated counts; compute totals; display section table; optionally export filtered CSV |
| Alternate flows | Empty result: zero summary; invalid filter identifier: 400; student access: forbidden |
| Postconditions | Report displayed/downloaded without modifying academic records |

## Diagram draft sources

### Student use cases (new)

Mermaid flowchart notation as an editable drafting aid for a UML use-case
diagram. Publish as a UML system boundary with actors outside, ellipses inside,
and solid actor associations in the final design tool.

```mermaid
flowchart LR
    S[Student]
    subgraph System[Academic Course and Schedule Planner]
        U21([UC-21 Manage favorites])
        U22([UC-22 Compare plans])
        U23([UC-23 Monitor full section])
        U24([UC-24 View notifications])
        U14([Register for course])
    end
    S --- U21
    S --- U22
    S --- U23
    S --- U24
    S --- U14
```

### Administrator use cases (new)

```mermaid
flowchart LR
    A[Administrator]
    subgraph System[Academic Course and Schedule Planner]
        U25([UC-25 Generate enrollment report])
        Export([Export filtered CSV])
        Review([Decide review request])
        Section([Manage section capacity])
    end
    A --- U25
    A --- Export
    A --- Review
    A --- Section
    Export -.->|extends| U25
```

### Class diagram supplement — new repository classes

```mermaid
classDiagram
    BaseRepository <|-- FavoriteRepository
    BaseRepository <|-- WaitlistRepository
    BaseRepository <|-- NotificationRepository
    BaseRepository <|-- ReportRepository
    BaseRepository <|-- PlanRepository
    BaseRepository <|-- UnitOfWork
    RepositoryFactory *-- FavoriteRepository
    RepositoryFactory *-- WaitlistRepository
    RepositoryFactory *-- NotificationRepository
    RepositoryFactory *-- ReportRepository
    RepositoryFactory *-- PlanRepository
    RepositoryFactory *-- UnitOfWork
    class FavoriteRepository {
        +list_for_student(student_id)
        +ids_for_student(student_id)
    }
    class WaitlistRepository {
        +entries_for_student(student_id)
        +add(student_id, section_id)
        +cancel(student_id, section_id)
    }
    class NotificationRepository {
        +create(student_id, category, message)
        +mark_read(student_id, notification_id)
        +unread_count(student_id)
    }
    class ReportRepository {
        +enrollment_rows(semester_id, course_id)
    }
    class PlanRepository {
        +get_draft(student_id, plan_id)
        +comparison_sections(student_id, plan_id)
    }
    class UnitOfWork {
        +transaction()
    }
```

### Sequence — drop a full section and notify waiting students

```mermaid
sequenceDiagram
    actor Student
    participant C as Registration controller
    participant S as Registration service
    participant F as RepositoryFactory
    participant U as UnitOfWork
    participant E as EnrollmentRepository
    participant W as WaitlistRepository
    participant N as NotificationRepository
    participant DB as SQLite
    Student->>C: POST drop (CSRF)
    C->>S: drop_enrollment(student_id, enrollment_id)
    S->>F: repositories()
    F-->>S: shared repository set
    S->>U: transaction()
    U->>DB: BEGIN IMMEDIATE
    S->>E: verify owned enrollment and open period
    alt permitted
        S->>E: mark dropped; release seat
        E->>DB: update enrollment and section
        opt full-to-open transition during period
            S->>W: students_for_section(section_id)
            W->>DB: SELECT waiting students
            loop each waiting student
                S->>N: create seat-available notification
                N->>DB: INSERT notification
            end
        end
        U->>DB: COMMIT
        S-->>C: success
    else rejected or exception
        U->>DB: ROLLBACK
        S-->>C: errors
    end
    C-->>Student: Redirect to registration
```

This is a targeted extension diagram. Update the full prior class diagram,
its multiplicities and remaining original use cases in the versioned design.

## Local test procedure

Extract into a new test directory, not directly over the Git clone.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m database.seed
python -m database.demo_evolution
python -m pytest -q
python -m flask --app run run --port 5000
```

The optional evolution demo command is for a fresh demonstration database.
It adds two sample drafts and fills Calculus I's one-seat section with a
second demo student. It is repeatable without duplicate sample drafts and
does not drop any existing enrollments.

| Role | Email | Password |
|---|---|---|
| Student | student@example.com | Student123 |
| Second demo student | waitlist-demo@example.com | DemoWait123 |
| Administrator | admin@example.com | Admin123 |

For the waitlist test, use separate browser profiles or an incognito window:
1. Student: open Courses and save/remove a favorite.
2. Student: open Compare Plans, choose both sample plans. One has two
   conflicting sections (7 credits); the other has Linear Algebra (3 credits).
3. Student: open Registration and join the full Calculus I section.
4. Second demo student: drop Calculus I; the first student's inbox now has a
   Seat available alert. First student may register if still eligible.
5. Student: submit an academic review; Admin: approve/reject it; Student:
   verify that the notification is visible and mark it read.
6. Admin: open Enrollment Reports, select a course and semester, download CSV.
   Attempt to open that admin URL while logged in as student: access denied.

Use synthetic data only. The demo credentials are not secure production accounts.

## Evidence and remaining tasks

See [testing record](docs/Bonus_Evolution_Testing.md). The coverage bonus,
the full SRS v2.0 and Design v2.0 PDFs, final hosted CI and student-side manual
screenshots remain separate work. Review these specifications and implementation
with the actual course requirements before submitting them.
