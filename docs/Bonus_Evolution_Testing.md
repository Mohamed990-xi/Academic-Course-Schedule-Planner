# Bonus evolution verification record

## Executed results — 17 December 2026

Tested the supplied architecture snapshot before changes: **81 passed**.
After adding FR-21–25: **102 passed in 13.48 seconds** (21 new tests).
The test databases are temporary and isolated.

### New tests

`tests/test_bonus_evolution.py` contains 11 isolated unit tests:
- test_favorite_requires_existing_course
- test_favorite_add_uses_student_and_course
- test_comparison_detects_overlap_but_not_adjacent_time
- test_comparison_counts_unique_course_credits
- test_comparison_rejects_identical_drafts
- test_period_includes_boundaries
- test_waitlist_rejects_available_section
- test_seat_alert_only_when_full_to_open
- test_seat_alert_targets_waiting_students
- test_report_aggregates_capacity_and_utilization
- test_report_empty_summary_and_csv_injection_protection

And 10 integration tests:
- test_favorites_unique_and_private
- test_plan_comparison_read_only_and_owned
- test_waitlist_positions_and_cancel_ownership
- test_drop_notifies_and_registration_removes_waitlist
- test_grade_completion_opens_seat_and_notifies_once
- test_capacity_increase_alerts_waitlist
- test_review_alert_private_and_read_controls
- test_reports_admin_only_and_csv_filters
- test_new_routes_csrf_role_and_large_id
- test_additive_schema_initialization_keeps_old_rows

### Run commands

```powershell
python -m pytest tests/test_bonus_evolution.py -q
python -m pytest -q
python -m scripts.verify_performance
python scripts/smoke_http.py http://127.0.0.1:5000
```

Last command requires running server and seeded demo accounts.

### Regression performance

The original performance script returned **100/100** representative actions
within three seconds. This tests in-process HTTP requests; it does not test
render time, network latency or all new feature actions.

### HTTP smoke

A Waitress server with a temporary SQLite database was started locally.
Both the original routes and all five new page routes returned HTTP 200
with the corresponding role. The timetable and transcript PDF signatures
and enrollment CSV format were checked. All checks passed. The optional
demo setup ran twice successfully.

### Pending verification

- Actual Windows browser-based manual exercise of all new workflows.
- Docker build/container verification and GitHub Actions in the real repository.
- Coverage bonus and measured branch/line coverage.
- Full versioned SRS and design deliverables.

Do not treat this record as proof of browser testing, remote GitHub CI,
production security or coverage targets.
