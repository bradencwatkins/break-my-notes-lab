"""Isolated, intentionally vulnerable exercises using fictional data."""
from pathlib import Path
from contextlib import closing
import sqlite3

from flask import Blueprint, abort, current_app, g, redirect, render_template, request, url_for

from .auth import login_required
from .db import get_db

bp = Blueprint("chapters", __name__)


def init_chapters(app):
    path = Path(app.config["QUERY_DATABASE"])
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY, owner_id INTEGER, title TEXT, body TEXT)")
        connection.executemany("INSERT OR IGNORE INTO records VALUES (?, ?, ?, ?)", [
            (201, 1, "Trail plan", "ALICE-SEARCH: start early."),
            (202, 2, "Project plan", "BOB-SEARCH-PRIVATE: build a pretend telescope."),
            (203, 1, "Reading plan", "ALICE-SEARCH: finish chapter two."),
        ])
    # Additive migration: never reset the learner's existing notes or source edits.
    with closing(sqlite3.connect(app.config["DATABASE"])) as connection, connection:
        connection.execute("CREATE TABLE IF NOT EXISTS lab_messages (id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL, body TEXT NOT NULL)")
        connection.execute("CREATE TABLE IF NOT EXISTS auth_attempts (bucket TEXT PRIMARY KEY, started INTEGER NOT NULL, attempts INTEGER NOT NULL)")


@bp.get("/labs/2")
@login_required
def search():
    term = request.args.get("q", "")
    if len(term) > 200:
        abort(400, description="Use a search of 200 characters or fewer.")
    # LAB 02: interpolation deliberately allows input to change SQL syntax.
    query = f"SELECT id, title, body FROM records WHERE owner_id = {g.user['id']} AND title LIKE '%{term}%'"
    database_uri = Path(current_app.config["QUERY_DATABASE"]).resolve().as_uri() + "?mode=ro"
    error, rows = None, []
    try:
        with closing(sqlite3.connect(database_uri, uri=True)) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(query).fetchall()
    except sqlite3.Error:
        error = "The query could not be parsed. A quote changed its SQL syntax."
    return render_template("search.html", rows=rows, term=term, error=error)


@bp.route("/labs/3", methods=["GET", "POST"])
@login_required
def board():
    if request.method == "POST":
        body = request.form.get("body", "").strip()
        if not body or len(body) > 1000:
            abort(400, description="Enter a message between 1 and 1,000 characters.")
        database = get_db()
        database.execute("INSERT INTO lab_messages (owner_id, body) VALUES (?, ?)", (g.user["id"], body))
        database.commit()
        return redirect(url_for("chapters.board"))
    messages = get_db().execute("SELECT m.id, u.username FROM lab_messages m JOIN users u ON u.id = m.owner_id ORDER BY m.id DESC LIMIT 10").fetchall()
    return render_template("board.html", messages=messages)


@bp.post("/labs/3/clear")
@login_required
def clear_board():
    database = get_db()
    database.execute("DELETE FROM lab_messages WHERE owner_id = ?", (g.user["id"],))
    database.commit()
    return redirect(url_for("chapters.board"))


@bp.get("/labs/3/preview/<int:message_id>")
@login_required
def preview(message_id):
    from .preview_style import PREVIEW_STYLE
    message = get_db().execute("SELECT body FROM lab_messages WHERE id = ?", (message_id,)).fetchone()
    if message is None:
        abort(404)
    return render_template("preview.html", message=message, preview_style=PREVIEW_STYLE)
