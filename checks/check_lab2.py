"""Check SQL injection behavior against a disposable, fake-data-only database."""
import argparse
from pathlib import Path
import tempfile

from app import create_app
from app.db import seed_db
from checks.helpers import login


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        app = create_app({"TESTING": True, "SECRET_KEY": "checks-only", "DATABASE": str(Path(directory) / "app.sqlite3")})
        with app.app_context():
            seed_db()
        client = app.test_client()
        login(client, "alice")
        normal = client.get("/labs/2", query_string={"q": "plan"})
        attack = client.get("/labs/2", query_string={"q": "' OR 1=1 -- "})
        quote = client.get("/labs/2", query_string={"q": "'"})
        checks = [
            ("Ordinary search returns Alice's results only", normal.status_code == 200 and b"ALICE-SEARCH" in normal.data and b"BOB-SEARCH-PRIVATE" not in normal.data),
            ("Known SQL injection reproduces" if args.baseline else "Injection cannot expose Bob's record", (b"BOB-SEARCH-PRIVATE" in attack.data) == args.baseline),
        ]
        if not args.baseline:
            checks.append(("Apostrophe is search data, not a query error", b"could not be parsed" not in quote.data))
        for label, passed in checks:
            print(f"{'PASS' if passed else 'FAIL'}  {label}")
        print("Vulnerable baseline check; not a security pass." if args.baseline else "Security verification; check all results above.")
        return int(not all(passed for _, passed in checks))


if __name__ == "__main__":
    raise SystemExit(main())
