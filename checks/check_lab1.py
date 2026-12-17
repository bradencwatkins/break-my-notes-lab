"""Verify real route behavior against isolated fixtures, without patching learner code."""
import argparse
from pathlib import Path
import tempfile

from app import create_app
from app.db import seed_db
from checks.helpers import login


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", action="store_true",
                        help="Confirm the intentional vulnerable baseline, NOT a security pass")
    args = parser.parse_args()
    failures = []

    def check(label, condition):
        print(f"{'PASS' if condition else 'FAIL'}  {label}")
        if not condition:
            failures.append(label)

    with tempfile.TemporaryDirectory() as folder:
        app = create_app({"TESTING": True, "SECRET_KEY": "verification-only-key",
                          "DATABASE": str(Path(folder) / "check.sqlite3")})
        with app.app_context():
            seed_db()
        alice, bob, anonymous = (app.test_client() for _ in range(3))
        login(alice, "alice")
        login(bob, "bob")
        print("\nVULNERABLE BASELINE CHECK (not a security pass)" if args.baseline else "\nLAB 01 SECURITY VERIFICATION")
        a = alice.get("/records/101")
        b = bob.get("/records/102")
        check("Alice reads her own note", a.status_code == 200 and b"ridge trail" in a.data)
        check("Bob reads his own note", b.status_code == 200 and b"BOB-PRIVATE" in b.data)
        a_other, b_other = alice.get("/records/102"), bob.get("/records/101")
        if args.baseline:
            check("Known defect: Alice can read Bob's synthetic note", a_other.status_code == 200 and b"BOB-PRIVATE" in a_other.data)
            check("Known defect: Bob can read Alice's note", b_other.status_code == 200 and b"ridge trail" in b_other.data)
        else:
            check("Alice cannot read Bob's note", a_other.status_code == 404 and b"BOB-PRIVATE" not in a_other.data)
            check("Bob cannot read Alice's note", b_other.status_code == 404 and b"ridge trail" not in b_other.data)
            missing = alice.get("/records/9999")
            check("Unauthorized and missing notes use the same response", a_other.status_code == 404 and a_other.data == missing.data)
        missing = alice.get("/records/9999")
        check("Missing note returns 404", missing.status_code == 404)
        for path in ["/records/101", "/records/102"]:
            response = anonymous.get(path)
            check(f"Logged-out {path} redirects without contents", response.status_code == 302 and b"ridge trail" not in response.data and b"BOB-PRIVATE" not in response.data)
        a_index, b_index = alice.get("/workspace"), bob.get("/workspace")
        check("Alice's index contains only her notes", b'href="/records/101"' in a_index.data and b'href="/records/102"' not in a_index.data)
        check("Bob's index contains only his notes", b'href="/records/102"' in b_index.data and b'href="/records/101"' not in b_index.data)
    print(f"\n{len(failures)} failing checks.")
    if args.baseline:
        print("Baseline confirmed." if not failures else "Baseline differs from the lesson fixtures.")
    else:
        print("Security rule verified." if not failures else "Ownership is not yet correctly enforced. Preserve this output as evidence.")
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
