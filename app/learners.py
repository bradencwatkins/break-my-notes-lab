"""Real learner accounts and progress, isolated from fictional lab identities."""
from contextlib import closing
from functools import wraps
from pathlib import Path
import re
import secrets
import sqlite3
import time

from flask import Blueprint, current_app, g, jsonify, make_response, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .security import clear_account_budget, login_budget

bp = Blueprint("learners", __name__)
_dummy_hash = generate_password_hash("not-a-learner-account")


def get_learner_db():
    if "learner_db" not in g:
        g.learner_db = sqlite3.connect(current_app.config["LEARNER_DATABASE"])
        g.learner_db.row_factory = sqlite3.Row
        g.learner_db.execute("PRAGMA foreign_keys = ON")
    return g.learner_db


def init_app(app):
    path = Path(app.config["LEARNER_DATABASE"])
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("CREATE TABLE IF NOT EXISTS learner_accounts (id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL)")
        connection.execute("CREATE TABLE IF NOT EXISTS learner_progress (learner_id INTEGER NOT NULL REFERENCES learner_accounts(id), chapter INTEGER NOT NULL, step INTEGER NOT NULL, furthest INTEGER NOT NULL, PRIMARY KEY(learner_id, chapter))")

    @app.teardown_appcontext
    def close_learner_db(error=None):
        database = g.pop("learner_db", None)
        if database is not None:
            database.close()


def current_progress(chapter):
    if not getattr(g, "learner", None):
        return None
    return get_learner_db().execute("SELECT step, furthest FROM learner_progress WHERE learner_id = ? AND chapter = ?", (g.learner["id"], chapter)).fetchone()


def require_learner(view):
    @wraps(view)
    def wrapped(**kwargs):
        if g.learner is None:
            return redirect(url_for("learners.login"))
        return view(**kwargs)
    return wrapped


def establish_learner(learner):
    # Preserve the independent lab role, but rotate form tokens on account changes.
    session["learner_id"] = learner["id"]
    session["learner_authenticated_at"] = time.time()
    session["csrf_token"] = secrets.token_hex(24)
    session.permanent = True


@bp.route("/account/login", methods=["GET", "POST"])
@bp.route("/account/register", methods=["GET", "POST"], endpoint="register")
def login():
    creating = request.path.endswith("register")
    error, status = None, 200
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()[:128]
        password = request.form.get("password", "")
        bucket = ("register:" if creating else "learner:") + username
        retry = login_budget(bucket)
        if retry:
            response = make_response(render_template("learner_login.html", creating=creating,
                                     error="Too many attempts. Try again in a minute."), 429)
            response.headers["Retry-After"] = str(retry)
            return response
        database = get_learner_db()
        if creating:
            if not re.fullmatch(r"[a-z0-9_-]{3,32}", username) or not 12 <= len(password) <= 128:
                error = "Use a 3–32 character username (letters, numbers, _ or -) and a password of 12–128 characters."
                status = 400
            else:
                try:
                    cursor = database.execute("INSERT INTO learner_accounts (username, password_hash) VALUES (?, ?)", (username, generate_password_hash(password)))
                    database.commit()
                    learner = {"id": cursor.lastrowid}
                except sqlite3.IntegrityError:
                    database.rollback()
                    error, status = "Could not create that account. Try a different username.", 400
        else:
            learner = database.execute("SELECT id, password_hash FROM learner_accounts WHERE username = ?", (username,)).fetchone()
            valid = check_password_hash(learner["password_hash"] if learner else _dummy_hash, password[:129])
            if not learner or not valid:
                error, status = "Username or password did not match.", 401
        if error is None:
            clear_account_budget(bucket)
            establish_learner(learner)
            return redirect(url_for("learners.account"))
    return render_template("learner_login.html", creating=creating, error=error), status


@bp.get("/account")
@require_learner
def account():
    progress = {row["chapter"]: row for row in get_learner_db().execute("SELECT chapter, step, furthest FROM learner_progress WHERE learner_id = ?", (g.learner["id"],))}
    return render_template("account.html", progress=progress)


@bp.post("/account/logout")
def logout():
    session.pop("learner_id", None)
    session.pop("learner_authenticated_at", None)
    session["csrf_token"] = secrets.token_hex(24)
    return redirect(url_for("auth.login"))


@bp.post("/api/progress")
def save_progress():
    if g.learner is None:
        return jsonify(error="Sign in to your learner account to save progress."), 401
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Expected chapter and step."), 400
    chapter, step = data.get("chapter"), data.get("step")
    if type(chapter) is not int or chapter not in range(1, 7) or type(step) is not int or not 0 <= step < (7 if chapter == 1 else 5):
        return jsonify(error="Invalid chapter or step."), 400
    database = get_learner_db()
    database.execute("INSERT INTO learner_progress VALUES (?, ?, ?, ?) ON CONFLICT(learner_id, chapter) DO UPDATE SET step=excluded.step, furthest=MAX(learner_progress.furthest, excluded.furthest)",
                     (g.learner["id"], chapter, step, step))
    database.commit()
    return jsonify(saved=True, chapter=chapter, step=step)
