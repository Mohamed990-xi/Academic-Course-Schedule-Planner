"""Compatibility functions; persistence lives in repositories."""
from app.repositories.factory import repositories
from app.repositories.admin_repository import SPECS


def rows(kind):
    return repositories().admin.rows(kind)


def save(kind, values, ident=None):
    return repositories().admin.save(kind, values, ident)


def remove(kind, ident):
    return repositories().admin.remove(kind, ident)
