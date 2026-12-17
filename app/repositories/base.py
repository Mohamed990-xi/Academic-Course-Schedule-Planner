"""Connection access and atomic transaction boundaries."""
from contextlib import contextmanager
from sqlite3 import IntegrityError

from app.repositories.errors import StorageConflict


class BaseRepository:
    def __init__(self, connection_provider):
        self._connection_provider = connection_provider

    @property
    def connection(self):
        # Resolve on demand to avoid sharing SQLite connections across requests.
        return self._connection_provider()


class UnitOfWork(BaseRepository):
    @contextmanager
    def transaction(self):
        connection = self.connection
        connection.execute('BEGIN IMMEDIATE')

        try:
            yield
            connection.commit()
        except IntegrityError as error:
            connection.rollback()
            raise StorageConflict(str(error)) from error
        except BaseException:
            connection.rollback()
            raise
