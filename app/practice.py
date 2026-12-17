"""Chapters 4–6 operate only on owner-scoped practice state."""
from contextlib import closing
import hashlib
import hmac
import sqlite3
import time

from flask import Blueprint, abort, current_app, g, render_template, request, session
from itsdangerous import BadData, URLSafeSerializer

from .auth import login_required
from .db import get_db

bp = Blueprint("practice", __name__)


def init_practice(app):
    with closing(sqlite3.connect(app.config["DATABASE"])) as connection, connection:
        connection.execute("CREATE TABLE IF NOT EXISTS practice_logs (owner_id INTEGER PRIMARY KEY, body TEXT NOT NULL, tag TEXT NOT NULL)")


def demo_form_valid(token, expected):
    # LAB 04: checks that a token exists on the server, not that the request matches.
    return bool(expected)


def demo_session_valid(issued_at, now):
    # LAB 05: rejects future tokens but forgets their maximum age.
    return now >= issued_at


def log_tag(body):
    key = current_app.config["SECRET_KEY"].encode()
    return hmac.new(key, b"lab6-log:" + body.encode(), hashlib.sha256).hexdigest()


def demo_log_valid(body, tag):
    # LAB 06: accepting a stored tag without checking it misses modifications.
    return bool(tag)


@bp.get("/labs/4")
@login_required
def csrf_demo():
    from .csrf_shop import SHOP_ORIGIN, LAB_ORIGIN
    return render_template("csrf_demo.html", shop_origin=SHOP_ORIGIN, lab_origin=LAB_ORIGIN)


@bp.get("/labs/4/deal")
def gift_page():
    from .csrf_shop import SHOP_ORIGIN
    return render_template("deal.html", shop_origin=SHOP_ORIGIN)


def demo_serializer():
    return URLSafeSerializer(current_app.config["SECRET_KEY"], salt="lab5-demo-session-only")


@bp.route("/labs/5", methods=["GET", "POST"])
@login_required
def session_demo():
    if request.method == "POST":
        action = request.form.get("action")
        if action not in {"fresh", "expired"}:
            abort(400, description="Choose a fresh or expired demo session.")
        issued_at = time.time() - (3600 if action == "expired" else 0)
        session["lab5_token"] = demo_serializer().dumps({"owner_id": g.user["id"], "issued_at": issued_at})
    result = None
    if token := session.get("lab5_token"):
        try:
            payload = demo_serializer().loads(token)
            now = time.time()
            age = max(0, int(now - payload["issued_at"]))
            accepted = payload["owner_id"] == g.user["id"] and demo_session_valid(payload["issued_at"], now)
            result = {"accepted": accepted, "age": age}
        except (BadData, KeyError, TypeError, ValueError):
            result = {"accepted": False, "age": None}
    return render_template("session_demo.html", result=result)


@bp.route("/labs/6", methods=["GET", "POST"])
@login_required
def log_demo():
    database = get_db()
    if request.method == "POST":
        action = request.form.get("action")
        if action == "create":
            body = '{"event":"demo purchase","amount":100}'
            database.execute("INSERT INTO practice_logs VALUES (?, ?, ?) ON CONFLICT(owner_id) DO UPDATE SET body=excluded.body, tag=excluded.tag",
                             (g.user["id"], body, log_tag(body)))
        elif action == "tamper":
            database.execute("UPDATE practice_logs SET body = ? WHERE owner_id = ?",
                             ('{"event":"demo purchase","amount":900}', g.user["id"]))
        else:
            abort(400, description="Choose create or tamper for the demo log.")
        database.commit()
    log = database.execute("SELECT body, tag FROM practice_logs WHERE owner_id = ?", (g.user["id"],)).fetchone()
    accepted = demo_log_valid(log["body"], log["tag"]) if log else None
    return render_template("log_demo.html", log=log, accepted=accepted)
