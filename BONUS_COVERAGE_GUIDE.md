# Bonus Part 3 — Flask Test Client Integration Suite & Coverage

## Objective

Enforce the course requirement of at least 80% test coverage of the controller
and repository layers in GitHub Actions. The supplied source snapshot is
commit `626ad06dcabce2c8424b4eda0f45c8b3f4114c03`. The implementation of all
25 functional requirements is kept unchanged. This extension adds tests,
a coverage runner, dependency and CI configuration, and documentation.

## Testing approach

- The new tests use Flask's real `app.test_client()`, actual form login and
  CSRF tokens. Each test creates a new application in the testing profile
  with a separate temporary SQLite database.
- Requests pass through the original controllers, services, repositories and
  transaction boundaries. Tests verify both HTTP responses and persisted
  records; they do not mock the application behavior in these workflows.
- Existing unit, integration, concurrency and security tests are still run.
- Four separate unit tests verify that the coverage gate handles its input
  correctly. Their synthetic report values are not project coverage evidence.

## Coverage measurement

The entire pytest suite runs with pytest-cov against exactly
`app.controllers` and `app.repositories`. There are no omitted files or
exclude directives introduced by this change.

The script uses executable statement (line) coverage, not branch coverage:

    coverage percentage = 100 * covered statements / total statements

- pytest-cov fails if the combined coverage is below 80%.
- The verification script additionally sums covered/total statements by layer
  and requires **both** controllers and repositories to reach 80%.
- A failed test run, a missing JSON report, or an absent required layer fails
  the verification. A high score for one layer cannot conceal a low score
  for the other.
- Coverage is not a correctness or security guarantee. Even full statement
  coverage does not exercise every decision, input combination or possible
  execution path.

## Local verification

From a freshly extracted project directory in Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m scripts.verify_coverage
```

You do **not** need to start Flask or initialize your personal database.
The test fixtures initialize temporary databases automatically.

To see only the new HTTP integration tests:

```powershell
python -m pytest tests/test_bonus_coverage.py -q
```

To inspect the generated HTML coverage report:

```powershell
Start-Process ".\coverage_reports\html\index.html"
```

The runner also writes `coverage_reports/coverage.json` and
`coverage_reports/coverage.xml`. These are generated outputs and ignored by
Git; CI archives them as a workflow artifact.

## CI/CD

The existing `.github/workflows/phase5-ci.yml` now runs:
1. Check out the selected ref.
2. Install Python 3.10 and requirements (including pytest-cov).
3. Run `python -m scripts.verify_coverage` and enforce both 80% layer gates.
4. Upload coverage reports as the artifact `academic-planner-coverage`.
5. Build the existing Docker image.
6. Start the container and run the existing real HTTP smoke suite.
7. Clean up the container.

The hosted runner must actually complete successfully; the local results do
not prove GitHub Actions or Docker execution.

## Evidence to capture on GitHub

After pushing the dedicated testing-coverage branch, open the Actions run,
then the test-and-build job.
- Expand **Run all automated tests with pytest-cov (80% per layer)**.
- Capture the table with module coverage, pytest's passed-test count, and
  the two explicit layer PASS messages. Use the actual hosted results.
- Capture the green overall workflow status after the Docker and smoke steps.
- Download the coverage artifact if detailed HTML/JSON/XML reports are needed.
- After merge, verify the final main workflow as well; retain the bonus branch.

The final Bonus Report should distinguish the locally executed verification
from the hosted evidence. Do not substitute local screenshots for the required
GitHub Actions screenshot.

See [the local verification record](docs/Bonus_Coverage_Testing.md) for the
actual execution results and test inventory. Review the tests and be prepared
to explain them during the lab discussion.
