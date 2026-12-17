"""Container entry point: initialize the schema and serve Flask with Waitress."""
import os

from waitress import serve
from app import create_app
from app.db import get_db
from config import BASE_DIR
from database.seed import seed


def main():
    if not os.getenv('SECRET_KEY'):
        raise SystemExit('Set SECRET_KEY before starting the server.')

    app = create_app('production')

    with app.app_context():
        db = get_db()
        schema_path = BASE_DIR / 'database' / 'schema.sql'
        db.executescript(schema_path.read_text(encoding='utf-8'))

        if os.getenv('DEMO_DATA') == '1':
            seed()

    port = int(os.getenv('PORT', '5000'))
    serve(app, host='0.0.0.0', port=port, threads=4)


if __name__ == '__main__':
    main()
