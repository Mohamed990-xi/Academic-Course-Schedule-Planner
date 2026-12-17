"""Administrator aggregate enrollment reports and CSV serialization."""
import csv
from io import StringIO

from app.repositories.factory import repositories


def report_summary(rows):
    capacity = sum(row['capacity'] for row in rows)
    occupied = sum(row['enrolled_count'] for row in rows)

    return {
        'sections': len(rows),
        'capacity': capacity,
        'occupied': occupied,
        'available': sum(row['available'] for row in rows),
        'waiting': sum(row['waiting'] for row in rows),
        'utilization': round(occupied * 100 / capacity, 1) if capacity else 0
    }


def enrollment_report(semester_id=None, course_id=None):
    rows = repositories().report.enrollment_rows(semester_id, course_id)

    return rows, report_summary(rows)


CSV_COLUMNS = (
    'course_code', 'course_name', 'section_number', 'semester_name', 'year',
    'capacity', 'enrolled_count', 'available', 'active', 'completed', 'dropped', 'waiting'
)


def csv_safe(value):
    # Prevent spreadsheet formula interpretation of administrator-entered text.
    if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
        return "'" + value

    if isinstance(value, str) and value.startswith(('\t', '\r', '\n')):
        return "'" + value

    return value


def enrollment_csv(rows):
    output = StringIO(newline='')
    writer = csv.writer(output)
    writer.writerow(CSV_COLUMNS)

    for row in rows:
        writer.writerow([csv_safe(row[column]) for column in CSV_COLUMNS])

    return output.getvalue()
