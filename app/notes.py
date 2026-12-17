from flask import Blueprint, abort, g, redirect, render_template, request, url_for

from .auth import login_required
from .db import get_db

bp = Blueprint("notes", __name__)


@bp.get("/")
def home():
    return redirect(url_for("chapter_index"))


@bp.get("/workspace")
@login_required
def index():
    notes = get_db().execute(
        "SELECT id, title, body FROM notes WHERE owner_id = ? ORDER BY id",
        (g.user["id"],),
    ).fetchall()
    return render_template("notes.html", notes=notes)


@bp.get("/records/<int:note_id>")
@login_required
def detail(note_id):
    # LAB 01: this handler deliberately omits an ownership check.
    # Your task is to repair the server's object authorization here.
    note = get_db().execute(
        "SELECT id, owner_id, title, body FROM notes WHERE id = ?",
        (note_id,),
    ).fetchone()
    if note is None:
        abort(404)
    return render_template("note.html", note=note)


@bp.get("/open-record")
@login_required
def open_record():
    record_id = request.args.get("id", "")
    if not record_id.isascii() or not record_id.isdigit() or len(record_id) > 9:
        abort(400, description="Enter a numeric record ID, such as 101.")
    return redirect(url_for("notes.detail", note_id=int(record_id)))


@bp.get("/notes")
def legacy_index():
    return redirect(url_for("notes.index"))


@bp.get("/notes/<int:note_id>")
def legacy_detail(note_id):
    return redirect(url_for("notes.detail", note_id=note_id))
