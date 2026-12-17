"""Button-only fictional lab roles, never learner-account authentication."""
from functools import wraps

from flask import Blueprint, abort, g, redirect, render_template, request, session, url_for

from .db import get_db

bp = Blueprint("auth", __name__)


def login_required(view):
    @wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            return redirect(url_for("auth.login", chapter=g.chapter))
        return view(**kwargs)
    return wrapped


@bp.get("/login")
def login():
    return render_template("login.html")


@bp.post("/lab/login")
def select_role():
    role = request.form.get("role", "")
    if role not in {"alice", "bob"}:
        abort(400, description="Choose Alice or Bob for the lab.")
    user = get_db().execute("SELECT id FROM users WHERE username = ?", (role,)).fetchone()
    if user is None:
        abort(400, description="Initialize the fictional lab accounts first.")
    clear_lab_role()
    session["user_id"] = user["id"]
    session.permanent = True
    return redirect(url_for("notes.index") if g.chapter == 1 else f"/labs/{g.chapter}")


def clear_lab_role():
    for key in list(session):
        if key in {"user_id", "authenticated_at"} or key.startswith(("lab4_", "lab5_")):
            session.pop(key, None)


@bp.post("/logout")
def logout():
    clear_lab_role()
    return redirect(url_for("auth.login", chapter=g.chapter))
