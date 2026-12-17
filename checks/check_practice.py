"""Behavioral checks for the isolated practice exercises."""
import argparse
from pathlib import Path
import re
import tempfile
import time

from app import create_app
from app.db import seed_db
from app.practice import demo_session_valid
from app.csrf_shop import create_shop_app, HOME, CAMPUS, DEPOT
from checks.helpers import csrf, login


def verify_chapter(chapter):
    parser = argparse.ArgumentParser(description=f"Verify Chapter {chapter}; --baseline confirms the intended flaw, not security.")
    parser.add_argument("--baseline", action="store_true")
    baseline = parser.parse_args().baseline
    checks = []

    def check(label, condition):
        checks.append(condition)
        print(f"{'PASS' if condition else 'FAIL'}  {label}")

    def accepted(response):
        return b"<strong>Accepted</strong>" in response.data

    with tempfile.TemporaryDirectory() as directory:
        app = create_app({"TESTING": True, "SECRET_KEY": "practice-check-only", "DATABASE": str(Path(directory) / "app.sqlite3")})
        with app.app_context():
            seed_db()
        client = app.test_client()
        login(client, "alice")
        path = f"/labs/{chapter}"

        def post(**values):
            return client.post(path, data={"csrf_token": csrf(client), **values})

        if chapter == 4:
            shop = create_shop_app(app.config["SECRET_KEY"])
            browser = shop.test_client()
            browser.get("/shop/enter/alice")
            page = browser.get("/shop")
            token = re.search(rb'name="shop_token" value="([a-f0-9]+)"', page.data).group(1).decode()
            normal = browser.post("/shop/address", data={"address": CAMPUS, "shop_token": token}, headers={"Origin": "http://127.0.0.1:5001"})
            check("Normal shop form saves campus address", normal.status_code == 200 and CAMPUS.encode() in normal.data)
            missing = browser.post("/shop/address", data={"address": DEPOT}, headers={"Origin": "http://127.0.0.1:5000"})
            check("Known forged-address flaw" if baseline else "Gift page's forged change is rejected", missing.status_code == (200 if baseline else 403))
            wrong = browser.post("/shop/address", data={"address": HOME, "shop_token": "wrong"})
            check("Known incorrect-token flaw" if baseline else "Incorrect shop token is rejected", wrong.status_code == (200 if baseline else 403))
            if not baseline:
                check("Forged request preserves delivery address", CAMPUS.encode() in missing.data and DEPOT.encode() not in missing.data)
            check("Reset always needs the real shop token", browser.post("/shop/reset").status_code == 403)
        elif chapter == 5:
            check("Fresh signed demo token is accepted", accepted(post(action="fresh")))
            check("Known expiry flaw" if baseline else "Expired signed demo token is rejected", accepted(post(action="expired")) == baseline)
            now = time.time()
            check("Future timestamp is rejected", not demo_session_valid(now + 100, now))
            with client.session_transaction() as state:
                state["lab5_token"] = "invalid.signature"
            check("Tampered signature is rejected", not accepted(client.get(path)))
        elif chapter == 6:
            check("Original signed log is accepted", accepted(post(action="create")))
            tampered = post(action="tamper")
            check("Tamper changes only demo content", b'&quot;amount&quot;:900' in tampered.data or b'"amount":900' in tampered.data or b'&#34;amount&#34;:900' in tampered.data)
            check("Known integrity flaw" if baseline else "Modified log is rejected", accepted(tampered) == baseline)
            check("New original log still passes", accepted(post(action="create")))
        check("Real site CSRF protection remains enabled", client.post(path, data={"action": "fresh"}).status_code == 400)
    print("Vulnerable baseline; not a security pass." if baseline else "Security verification; check the results above.")
    return int(not all(checks))
