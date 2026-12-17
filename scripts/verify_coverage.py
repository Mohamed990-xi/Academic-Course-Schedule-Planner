"""Run the complete pytest-cov suite and enforce an 80% line-coverage gate."""
import json
import subprocess
import sys
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / 'coverage_reports'
LAYERS = ('controllers', 'repositories')
MIN_COVERAGE = 80.0


def layer_totals(report, layer):
    """Aggregate covered executable statements, not per-file percentages."""
    covered = 0
    statements = 0

    for filename, file_report in report['files'].items():
        parts = PurePosixPath(filename.replace('\\', '/')).parts
        if not any(
            parts[index:index + 2] == ('app', layer)
            for index in range(len(parts) - 1)
        ):
            continue

        summary = file_report['summary']
        covered += summary['covered_lines']
        statements += summary['num_statements']

    return covered, statements


def verify_layers(report, minimum=MIN_COVERAGE):
    """Fail if either required layer is missing or falls below the threshold."""
    passed = True
    print('\nRequired coverage gates (line/statement coverage)')
    print('-' * 64)

    for layer in LAYERS:
        covered, statements = layer_totals(report, layer)
        percentage = 100 * covered / statements if statements else 0.0
        success = statements > 0 and covered * 100 >= minimum * statements
        outcome = 'PASS' if success else 'FAIL'

        print(
            f'app/{layer:<16} {covered:>4}/{statements:<4} '
            f'{percentage:>7.2f}%  {outcome} (minimum {minimum:.0f}%)'
        )
        passed = passed and success

    return passed


def main():
    REPORT_DIR.mkdir(exist_ok=True)
    report_json = REPORT_DIR / 'coverage.json'
    # Never evaluate a stale JSON report after a failed test run.
    report_json.unlink(missing_ok=True)

    command = [
        sys.executable, '-m', 'pytest', '-q',
        '--cov=app.controllers',
        '--cov=app.repositories',
        '--cov-report=term-missing',
        f'--cov-report=json:{report_json}',
        f'--cov-report=html:{REPORT_DIR / "html"}',
        f'--cov-report=xml:{REPORT_DIR / "coverage.xml"}',
        '--cov-fail-under=80'
    ]

    result = subprocess.run(command, cwd=ROOT, check=False)

    if result.returncode != 0:
        return result.returncode

    if not report_json.is_file():
        print('Coverage JSON missing; cannot verify required layers.', file=sys.stderr)
        return 1

    with report_json.open(encoding='utf-8') as stream:
        report = json.load(stream)

    if not verify_layers(report):
        print('Coverage gate failed.')
        return 1

    print('Coverage gate passed for both required layers.')
    print(f'HTML report: {REPORT_DIR / "html/index.html"}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
