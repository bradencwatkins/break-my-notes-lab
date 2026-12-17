from pathlib import Path
import secrets
import time

from flask import Flask, abort, g, render_template, request, session
from werkzeug.exceptions import SecurityError


def create_app(test_config=None):
    root = Path(__file__).resolve().parent.parent
    app = Flask(__name__, instance_path=str(root / "instance"))
    app.config.update(
        DATABASE=str(root / "instance" / "notes.sqlite3"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=64 * 1024,
        QUERY_DATABASE=None,
        LEARNER_DATABASE=None,
        TRUSTED_HOSTS=["localhost", "127.0.0.1", "[::1]"],
        PERMANENT_SESSION_LIFETIME=1800,
        SESSION_REFRESH_EACH_REQUEST=False,
        LOGIN_WINDOW_SECONDS=60,
    )
    if test_config is not None:
        app.config.update(test_config)
    if app.config["QUERY_DATABASE"] is None:
        app.config["QUERY_DATABASE"] = str(Path(app.config["DATABASE"]).with_name("query-lab.sqlite3"))
    if app.config["LEARNER_DATABASE"] is None:
        app.config["LEARNER_DATABASE"] = str(Path(app.config["DATABASE"]).with_name("learners.sqlite3"))
    if not app.config.get("SECRET_KEY"):
        Path(app.instance_path).mkdir(exist_ok=True)
        key_path = Path(app.instance_path) / "session.key"
        try:
            with key_path.open("x", encoding="utf-8") as key_file:
                key_file.write(secrets.token_hex(32))
        except FileExistsError:
            pass
        app.config["SECRET_KEY"] = key_path.read_text(encoding="utf-8")

    from . import auth, chapters, db, learners, notes, practice, tutorial
    db.init_app(app)
    chapters.init_chapters(app)
    practice.init_practice(app)
    learners.init_app(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(notes.bp)
    app.register_blueprint(tutorial.bp)
    app.register_blueprint(chapters.bp)
    app.register_blueprint(practice.bp)
    app.register_blueprint(learners.bp)

    @app.before_request
    def load_identity_and_check_csrf():
        parts = request.path.strip("/").split("/")
        g.chapter = int(parts[1]) if len(parts) > 1 and parts[0] == "labs" and parts[1] in {"1", "2", "3", "4", "5", "6"} else 1
        if request.endpoint in {"auth.login", "auth.select_role"}:
            requested_chapter = request.values.get("chapter", "1")
            if requested_chapter in {"1", "2", "3", "4", "5", "6"}:
                g.chapter = int(requested_chapter)
        if session.get("learner_id") and time.time() - session.get("learner_authenticated_at", 0) >= 1800:
            session.pop("learner_id", None)
            session.pop("learner_authenticated_at", None)
        learner_id = session.get("learner_id")
        g.learner = learners.get_learner_db().execute("SELECT id, username FROM learner_accounts WHERE id = ?", (learner_id,)).fetchone() if learner_id else None
        user_id = session.get("user_id")
        g.user = db.get_db().execute(
            "SELECT id, username FROM users WHERE id = ?", (user_id,)
        ).fetchone() if user_id else None
        if request.method == "POST":
            expected = session.get("csrf_token", "")
            supplied = request.headers.get("X-CSRF-Token", "") if request.is_json else request.form.get("csrf_token", "")
            if not expected or not secrets.compare_digest(expected, supplied):
                abort(400, description="This form expired. Reload the page and try again.")

    @app.context_processor
    def template_context():
        from .course import CHAPTERS
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(24)
        names = {1: "ACCESS CONTROL", 2: "SQL INJECTION", 3: "STORED XSS", 4: "CSRF TOKENS", 5: "SESSION EXPIRY", 6: "LOG INTEGRITY"}
        chapter = getattr(g, "chapter", 1)
        progress = learners.current_progress(chapter)
        return {"csrf_token": session["csrf_token"], "chapter": chapter,
                "chapter_title": names[chapter], "saved_step": progress["step"] if progress else 0,
                "has_learner": bool(getattr(g, "learner", None)), "course": CHAPTERS,
                "has_workbook": request.blueprint != "learners" and request.endpoint not in {"chapter_index", "about"},
                "is_chapter_index": request.endpoint == "chapter_index"}

    @app.after_request
    def response_headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; object-src 'none'; "
            "base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
        )
        if request.endpoint == "chapters.preview" and response.status_code == 200:
            from .preview_style import PREVIEW_STYLE_HASH
            # Only the isolated child document executes the teaching payload.
            response.headers["Content-Security-Policy"] = (
                "default-src 'none'; script-src 'unsafe-inline'; connect-src 'none'; "
                f"style-src 'sha256-{PREVIEW_STYLE_HASH}'; "
                "form-action 'none'; base-uri 'none'; frame-ancestors 'self'; sandbox allow-scripts"
            )
        if request.endpoint == "practice.gift_page":
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; script-src 'none'; object-src 'none'; base-uri 'none'; "
                "form-action http://127.0.0.1:5001; frame-ancestors 'none'"
            )
        return response

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", code=404,
                               title="Record unavailable.",
                               message="This record is missing or unavailable to you."), 404

    @app.errorhandler(400)
    def bad_request(error):
        if isinstance(error, SecurityError):
            return "Invalid host.", 400, {"Content-Type": "text/plain; charset=utf-8"}
        return render_template("error.html", code=400,
                               title="Let's try that again.", message=error.description), 400

    @app.errorhandler(413)
    def too_large(error):
        return render_template("error.html", code=413, title="Request too large.",
                               message="Keep this lab request under 64 KB."), 413

    @app.get("/labs/1")
    def lab_one():
        return render_template("lab.html")

    @app.get("/labs")
    def chapter_index():
        progress = {}
        if g.learner is not None:
            progress = {row["chapter"]: row for row in learners.get_learner_db().execute(
                "SELECT chapter, step, furthest FROM learner_progress WHERE learner_id = ?", (g.learner["id"],))}
        return render_template("index.html", progress=progress)

    @app.get("/about")
    def about():
        return render_template("about.html")

    return app
