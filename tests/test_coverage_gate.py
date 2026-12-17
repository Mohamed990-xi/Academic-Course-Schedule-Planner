"""Tests for the coverage gate itself; sample input is not project evidence."""
from scripts.verify_coverage import layer_totals, verify_layers


def file_summary(covered, statements):
    return {
        'summary': {
            'covered_lines': covered,
            'num_statements': statements
        }
    }


def test_gate_accepts_both_layers_at_threshold():
    report = {'files': {
        'app/controllers/a.py': file_summary(80, 100),
        'app/repositories/b.py': file_summary(90, 100)
    }}
    assert verify_layers(report)


def test_high_combined_percentage_cannot_hide_low_controller_coverage():
    report = {'files': {
        'app/controllers/a.py': file_summary(70, 100),
        'app/repositories/b.py': file_summary(900, 900)
    }}
    assert not verify_layers(report)


def test_missing_required_layer_fails():
    report = {'files': {
        'app/controllers/a.py': file_summary(90, 100),
        'app/services/b.py': file_summary(100, 100)
    }}
    assert not verify_layers(report)


def test_gate_counts_statements_and_normalizes_windows_paths():
    report = {'files': {
        'app/controllers/a.py': file_summary(1, 1),
        r'app\controllers\b.py': file_summary(80, 100),
        'app/repositories/b.py': file_summary(100, 100)
    }}
    assert layer_totals(report, 'controllers') == (81, 101)
