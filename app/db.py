import sqlite3
from flask import g, current_app
from config import BASE_DIR


def get_db():
    # Create a database connection if one does not exist
    if 'db' not in g:
        g.db = sqlite3.connect(
            current_app.config['DATABASE'],
            timeout=10
        )

        g.db.row_factory = sqlite3.Row

        # Enable foreign key constraints
        g.db.execute('PRAGMA foreign_keys=ON')

    return g.db


def close_db(error=None):
    # Close the database connection when it is no longer needed
    db = g.pop('db', None)

    if db is not None:
        db.close()


def init_app(app):
    app.teardown_appcontext(close_db)

    # Register a command to initialize the database schema
    @app.cli.command('init-db')
    def initialize():
        get_db().executescript(
            (BASE_DIR / 'database/schema.sql').read_text()
        )

        print('Schema initialized')