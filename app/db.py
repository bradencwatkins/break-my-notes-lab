import sqlite3
from contextlib import closing
from pathlib import Path

import click
from flask import current_app, g
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def seed_db():
    db = get_db()
    db.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
    for user_id, username in [(1, "alice"), (2, "bob")]:
        db.execute("INSERT INTO users VALUES (?, ?, ?)",
                   (user_id, username, generate_password_hash(f"{username}-field-notes")))
    db.executemany("INSERT INTO notes VALUES (?, ?, ?, ?)", [
        (101, 1, "A weekend off the grid", "Saturday: take the ridge trail before sunrise.\n\nPack a thermos, a paper map, and absolutely no work.\n\nFind a good spot to watch the light change."),
        (102, 2, "The thing I'm building", "BOB-PRIVATE: a tiny observatory for the backyard.\n\nThis is fictional private data for the local lab. Alice should never receive this note."),
        (103, 1, "Things worth reading", "1. A book about how systems fail.\n2. A field guide to local birds.\n3. That article I keep meaning to finish.\n\nLeave room for something unexpected."),
    ])
    db.commit()


@click.command("init-db")
@click.option("--reset", is_flag=True, help="Explicitly replace this project's seeded database.")
@with_appcontext
def init_db_command(reset):
    path = Path(current_app.config["DATABASE"])
    if path.exists() and not reset:
        with closing(sqlite3.connect(path)) as connection:
            initialized = connection.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'users'").fetchone()
        if initialized:
            raise click.ClickException("Database already exists. Use --reset to replace the lab fixtures.")
    path.parent.mkdir(parents=True, exist_ok=True)
    seed_db()
    click.echo("Seeded fictional lab roles. Choose Use Alice or Use Bob in the app.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
