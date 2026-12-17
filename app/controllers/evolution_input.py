"""Validate IDs before passing them into SQLite-backed services."""
from flask import abort


def valid_id(value):
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError):
        abort(400)

    if not 0 < number <= 9223372036854775807:
        abort(400)

    return number


def optional_id(source, name):
    value = source.get(name, '')

    return valid_id(value) if value else None
