import sqlite3
from flask import g, current_app
from config import BASE_DIR


# Open a database connection if one does not already exist
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(
            current_app.config['DATABASE'],
            timeout=10
        )

        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys=ON')

    return g.db


# Close the database connection
def close_db(error=None):
    db = g.pop('db', None)

    if db is not None:
        db.close()


# Initialize the database and register cleanup
def init_app(app):
    app.teardown_appcontext(close_db)

    # Command to initialize the database schema
    @app.cli.command('init-db')
    def initialize():
        get_db().executescript(
            (BASE_DIR / 'database/schema.sql').read_text()
        )

        print('Schema initialized')