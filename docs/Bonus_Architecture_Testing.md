# Bonus Part 1 — local architecture reference verification

Base source: `e1f48c5ba01e3b5a2e8a34c56f03344cf6e03525`.

Test environment: Python 3.12.16, Flask 3.1.3, pytest 9.2.0 on Linux.

| Verification | Observed result |
| --- | --- |
| Original baseline before refactoring | 62 passed |
| Combined architecture build | 81 passed in 10.27 s |
| New focused architecture tests | 19 cases (14 isolated unit tests including mocks; 5 app-assembly checks) |
| Performance script | 100/100 actions within 3 seconds; maximum observed 0.0148 s |
| Running production-profile Waitress HTTP smoke | Passed, including student and admin pages and both PDF downloads |
| UI and database schema | Original assets and schema retained |
| SQL in runtime controllers, services or model compatibility functions | None found by source scan |

The benchmark measures in-process HTTP requests, not network/browser rendering. The earlier baseline limitations are not resolved by architecture refactoring. GitHub Actions, Docker build and Windows verification must be run on the actual branch. The >=80% coverage requirement is a separate bonus item and is not yet claimed.
