from app.repositories.factory import repositories
from app.adapters.pdf_adapter import pdf_exporter


DAYS = [
    'Sunday', 'Monday', 'Tuesday', 'Wednesday',
    'Thursday', 'Friday', 'Saturday'
]


def weekly_timetable(student_id, semester_id=None):
    semesters = repositories().timetable.available_semesters()
    active = repositories().enrollment.active_sections(student_id)

    if semester_id is None:
        active_semesters = {section['semester_id'] for section in active}

        semester = next(
            (item for item in semesters if item['semester_id'] in active_semesters),
            semesters[0] if semesters else None
        )
    else:
        semester = next(
            (item for item in semesters if item['semester_id'] == semester_id),
            None
        )

        if semester is None:
            raise ValueError('Semester not found.')

    rows = []
    sections = []

    if semester is not None:
        sections = [
            section for section in active
            if section['semester_id'] == semester['semester_id']
        ]

        starts = sorted({section['start_time'] for section in sections})

        for start in starts:
            row = {'start': start, 'days': {}}

            for day in DAYS:
                row['days'][day] = [
                    section for section in sections
                    if section['day'] == day and section['start_time'] == start
                ]

            rows.append(row)

    return {
        'semester': semester,
        'semesters': semesters,
        'days': DAYS,
        'rows': rows,
        'sections': sections,
        'total_credits': sum(section['credit_hours'] for section in sections)
    }


def timetable_pdf(timetable):
    return pdf_exporter().export_timetable(timetable)
