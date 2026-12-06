from app.db import get_db


# Define the allowed tables, primary keys, and fields
SPECS = {
    'courses': (
        'Courses',
        'course_id',
        ('course_code', 'course_name', 'credit_hours')
    ),

    'sections': (
        'Sections',
        'section_id',
        (
            'course_id',
            'semester_id',
            'section_number',
            'capacity',
            'day',
            'start_time',
            'end_time'
        )
    ),

    'periods': (
        'AddDropPeriods',
        'period_id',
        ('semester_id', 'start_datetime', 'end_datetime')
    ),
}


# Retrieve all records from the selected table
def rows(kind):
    table, key, fields = SPECS[kind]

    return get_db().execute(
        f'SELECT * FROM {table} ORDER BY {key}'
    ).fetchall()


# Add a new record or update an existing one
def save(kind, values, ident=None):
    table, key, fields = SPECS[kind]
    db = get_db()

    if ident is None:
        db.execute(
            f'INSERT INTO {table} ({",".join(fields)}) '
            f'VALUES ({",".join("?" for _ in fields)})',
            values
        )

    else:
        result = db.execute(
            f'UPDATE {table} SET '
            + ','.join(f'{f}=?' for f in fields)
            + f' WHERE {key}=?',
            (*values, ident)
        )

        if not result.rowcount:
            raise ValueError('Record not found.')


# Delete a record using its primary key
def remove(kind, ident):
    table, key, _ = SPECS[kind]

    get_db().execute(
        f'DELETE FROM {table} WHERE {key}=?',
        (ident,)
    )