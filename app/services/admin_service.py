from datetime import datetime, time
from app.db import get_db
from app.models.admin import save, remove


# Make sure numeric values are positive
def positive(value):
    n = int(value)

    if n <= 0:
        raise ValueError('Numbers must be positive.')

    return n


# Add or update academic records
def change(kind, form, ident=None):
    db = get_db()

    with db:
        db.execute('BEGIN IMMEDIATE')

        # Validate course information
        if kind == 'courses':
            code = form['course_code'].strip().upper()
            name = form['course_name'].strip()

            if not code or not name or len(code) > 20 or len(name) > 150:
                raise ValueError('Enter a valid course code and title.')

            values = (
                code,
                name,
                positive(form['credit_hours'])
            )

        # Validate section information
        elif kind == 'sections':
            day = form['day']
            start = time.fromisoformat(form['start_time'])
            end = time.fromisoformat(form['end_time'])

            if day not in (
                'Sunday', 'Monday', 'Tuesday', 'Wednesday',
                'Thursday', 'Friday', 'Saturday'
            ) or end <= start:
                raise ValueError('Invalid weekly meeting time.')

            values = tuple(
                positive(form[k])
                for k in (
                    'course_id',
                    'semester_id',
                    'section_number',
                    'capacity'
                )
            ) + (
                day,
                start.strftime('%H:%M'),
                end.strftime('%H:%M')
            )

            # Check existing enrollments before updating a section
            if ident is not None:
                old = db.execute(
                    'SELECT * FROM Sections WHERE section_id=?',
                    (ident,)
                ).fetchone()

                active = db.execute(
                    "SELECT COUNT(*) FROM Enrollments "
                    "WHERE section_id=? AND status='Active'",
                    (ident,)
                ).fetchone()[0]

                # Prevent reducing capacity below existing enrollment
                if old and values[3] < max(active, old['enrolled_count']):
                    raise ValueError(
                        'Capacity cannot be below active enrollment.'
                    )

                # Prevent moving sections that have academic records
                if (
                    old
                    and db.execute(
                        'SELECT 1 FROM Enrollments WHERE section_id=?',
                        (ident,)
                    ).fetchone()
                    and (values[0], values[1]) != (
                        old['course_id'], old['semester_id']
                    )
                ):
                    raise ValueError(
                        'Cannot move a section with academic records.'
                    )

        # Validate the registration period
        else:
            start = datetime.fromisoformat(form['start_datetime'])
            end = datetime.fromisoformat(form['end_datetime'])

            if start.tzinfo or end.tzinfo or end <= start:
                raise ValueError('End must follow start (local time).')

            values = (
                positive(form['semester_id']),
                start.isoformat(),
                end.isoformat()
            )

        # Save the validated record
        save(kind, values, ident)


# Delete an academic record
def delete(kind, ident):
    db = get_db()

    with db:
        db.execute('BEGIN IMMEDIATE')
        remove(kind, ident)


# Add or remove a course prerequisite
def prerequisite(course, required, delete=False):
    course = positive(course)
    required = positive(required)

    db = get_db()

    with db:
        db.execute('BEGIN IMMEDIATE')

        # Remove an existing prerequisite
        if delete:
            db.execute(
                'DELETE FROM CoursePrerequisites '
                'WHERE course_id=? AND prerequisite_course_id=?',
                (course, required)
            )

            return

        # Prevent self-referencing and circular prerequisites
        if course == required or db.execute(
            'WITH RECURSIVE chain(id) AS ('
            'SELECT ? UNION '
            'SELECT p.prerequisite_course_id '
            'FROM CoursePrerequisites p '
            'JOIN chain c ON p.course_id=c.id'
            ') SELECT 1 FROM chain WHERE id=?',
            (required, course)
        ).fetchone():
            raise ValueError('Prerequisites cannot form a cycle.')

        # Save the new prerequisite relationship
        db.execute(
            'INSERT INTO CoursePrerequisites VALUES (?,?)',
            (course, required)
        )