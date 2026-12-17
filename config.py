"""Configuration profiles for the application's lifecycle."""
import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


class Config:
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

    @classmethod
    def environment_overrides(cls):
        # Read environment variables at app creation, not module import.
        return {
            'DATABASE': Path(os.getenv(
                'DATABASE_PATH',
                str(BASE_DIR / 'instance' / 'academic_planner.db')
            )),
            'SECRET_KEY': os.getenv('SECRET_KEY'),
            'SESSION_COOKIE_SECURE': os.getenv('COOKIE_SECURE') == '1'
        }


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False


CONFIGURATIONS = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig
}
