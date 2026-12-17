import os
from pathlib import Path


# Get the project's base directory
BASE_DIR = Path(__file__).resolve().parent


class Config:
    # Database location
    DATABASE = Path(os.getenv(
        'DATABASE_PATH',
        str(BASE_DIR / 'instance' / 'academic_planner.db')
    ))

    # Application secret key
    SECRET_KEY = os.getenv('SECRET_KEY')

    # Session cookie security settings
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'