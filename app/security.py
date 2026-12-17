"""Small SQLite-backed login budget for the single-host local lab."""
import hashlib
import time

from flask import current_app, request

from .db import get_db


def login_budget(username):
    now = int(time.time())
    window = current_app.config["LOGIN_WINDOW_SECONDS"]
    buckets = [(f"ip:{request.remote_addr}", 20), (f"account:{username.casefold()}", 5)]
    database = get_db()
    database.execute("BEGIN IMMEDIATE")
    try:
        database.execute("DELETE FROM auth_attempts WHERE started <= ?", (now - window,))
        for name, limit in buckets:
            key = hashlib.sha256(name.encode()).hexdigest()
            row = database.execute("SELECT started, attempts FROM auth_attempts WHERE bucket = ?", (key,)).fetchone()
            if row and row["attempts"] >= limit:
                database.commit()
                return max(1, row["started"] + window - now)
        for name, limit in buckets:
            key = hashlib.sha256(name.encode()).hexdigest()
            database.execute("INSERT INTO auth_attempts VALUES (?, ?, 1) ON CONFLICT(bucket) DO UPDATE SET attempts = attempts + 1", (key, now))
        database.commit()
    except Exception:
        database.rollback()
        raise
    return 0


def clear_account_budget(username):
    key = hashlib.sha256(f"account:{username.casefold()}".encode()).hexdigest()
    database = get_db()
    database.execute("DELETE FROM auth_attempts WHERE bucket = ?", (key,))
    database.commit()
