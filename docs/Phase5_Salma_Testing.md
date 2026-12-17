# Salma module — development verification

Baseline: main commit e5124e4, containing Mohamed's verified CI retry fix.

- 29 inherited tests and 16 new tests passed (45 total) on the reference
  build using Python 3.12 and pytest 9.2.
- The new suite verifies grade input validation, completing an enrollment,
  correction without double seat release, rollback, rejecting dropped grades,
  chronological repeat history, latest-grade CGPA, same-semester duplicate
  prevention, graduation requirement validation, request submission and
  approval/rejection, denial of duplicate and concurrent decisions, privacy,
  role checks, CSRF protection and actual rendered Flask routes.
- A Waitress server on a temporary database passed the expanded HTTP smoke
  test for both student and administrator routes, including PDF export.
- The inherited 100-action in-process performance test was rerun. This
  does not replace measuring representative end-user actions on the team's
  demonstration computer.
- Docker image build and GitHub-hosted CI must be verified after pushing
  Salma's branch. Windows browser compatibility and real-user usability
  tests are still required on the integrated build. No final report claims
  are made here.
