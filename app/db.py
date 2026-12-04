"""SQLite user store for the lab app.

!!! INTENTIONALLY VULNERABLE (lab only) !!!
In vulnerable mode `check_login` builds SQL with an f-string (SQL injection, scenario 3).
Passwords are stored in plain text to keep the classic login-bypass demo simple;
a real application must hash them (out of scope for this lab).
"""

import sqlite3

_db_path: str | None = None


def init_db(path: str, admin_password: str) -> None:
    """Create the users table if needed, (re)seed the admin user and remember the path."""
    global _db_path
    _db_path = path
    with sqlite3.connect(path) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT NOT NULL)"
        )
        conn.execute(
            "INSERT OR REPLACE INTO users (username, password) VALUES (?, ?)",
            ("admin", admin_password),
        )


def check_login(username: str, password: str, hardened: bool) -> bool:
    """True if a user with this username and password exists."""
    if _db_path is None:
        raise RuntimeError("init_db() must be called first")
    with sqlite3.connect(_db_path) as conn:
        if hardened:
            # Parameterized query: the driver sends SQL and data separately, so
            # input can never change the query's structure.
            row = conn.execute(
                "SELECT 1 FROM users WHERE username = ? AND password = ?",
                (username, password),
            ).fetchone()
        else:
            # VULNERABLE: user input is pasted into the SQL text.
            # username = "admin' --" turns the password check into a comment.
            query = f"SELECT 1 FROM users WHERE username = '{username}' AND password = '{password}'"
            try:
                row = conn.execute(query).fetchone()
            except sqlite3.Error:
                return False  # broken SQL from bad input = failed login (sqlmap still detects it)
    return row is not None
