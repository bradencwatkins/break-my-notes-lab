"""Verify rendered output; browser execution evidence must be collected separately."""
import argparse
from pathlib import Path
import re
import tempfile

from app import create_app
from app.db import seed_db
from checks.helpers import csrf, login

PAYLOAD = "<script>document.getElementById('demo-status').textContent='Script ran';</script>"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        app = create_app({"TESTING": True, "SECRET_KEY": "checks-only", "DATABASE": str(Path(directory) / "app.sqlite3")})
        with app.app_context():
            seed_db()
        alice, bob = app.test_client(), app.test_client()
        login(alice, "alice")
        alice.post("/labs/3", data={"body": PAYLOAD, "csrf_token": csrf(alice)})
        login(bob, "bob")
        board = bob.get("/labs/3")
        preview_url = re.search(rb'src="(/labs/3/preview/\d+)"', board.data).group(1).decode()
        preview = bob.get(preview_url)
        normal_post = alice.post("/labs/3", data={"body": "Ordinary message", "csrf_token": csrf(alice)})
        normal_url = re.search(rb'src="(/labs/3/preview/\d+)"', bob.get("/labs/3").data).group(1).decode()
        checks = [
            ("Stored message is shared with Bob", preview.status_code == 200 and b"demo-status" in preview.data),
            ("Known unsafe output reproduces" if args.baseline else "Script tags are escaped", (PAYLOAD.encode() in preview.data) == args.baseline),
            ("Ordinary messages still display", normal_post.status_code == 302 and b"Ordinary message" in bob.get(normal_url).data),
            ("Preview stays sandboxed", b'sandbox="allow-scripts"' in board.data and "sandbox allow-scripts" in preview.headers["Content-Security-Policy"]),
        ]
        if not args.baseline:
            checks.append(("Escaped script is displayed as text", b"&lt;script&gt;" in preview.data))
        for label, passed in checks:
            print(f"{'PASS' if passed else 'FAIL'}  {label}")
        print("This check inspects HTML, not JavaScript execution. Verify the preview in your browser too.")
        print("Vulnerable baseline; not a security pass." if args.baseline else "Security verification; check all results above.")
        return int(not all(passed for _, passed in checks))


if __name__ == "__main__":
    raise SystemExit(main())
