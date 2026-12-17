"""Persistence errors exposed through the repository boundary."""
from sqlite3 import IntegrityError


class StorageConflict(IntegrityError):
    """A rejected data change caused by a storage constraint.

    Inherits the original SQLite exception for backwards compatibility with
    Phase 5 tests; callers catch this domain-facing error instead of SQLite.
    """
