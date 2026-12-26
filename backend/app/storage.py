"""Non-persistent SQLite readiness probe."""

import sqlite3
from contextlib import closing


def sqlite_ready() -> bool:
    """Check the embedded engine without creating a file or reading user data."""
    try:
        with closing(sqlite3.connect(":memory:")) as connection:
            return connection.execute("SELECT 1").fetchone() == (1,)
    except sqlite3.Error:
        return False
