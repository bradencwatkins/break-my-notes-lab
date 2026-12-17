# Chapter 5 — Session expiration

Open `/labs/5`. Tokens here are signed, owner-bound demo credentials with a separate serializer salt. They are not accepted as real login cookies. The site's real 30-minute session rule is unchanged.

1. Choose **Issue fresh session**. A new demo token should be accepted for 60 seconds.
2. Choose **Issue 1-hour-old session**. The fixture issuer creates an authentically signed but old token so you can test without waiting. The baseline incorrectly accepts it.
3. Signature validity and expiration are separate checks. A signed value does not expire by itself.
4. Choose **View check to fix**. In `app/practice.py`, change `demo_session_valid()` to require `0 <= now - issued_at <= 60`. Restart Python.
5. Fresh tokens should pass; old ones should fail. Run `.venv\Scripts\python.exe -m checks.check_lab5`. It also checks future issue times, invalid signatures, and preservation of real CSRF protection.

This illustrates expiry, not a complete session-management system. Revocation, concurrent sessions, and stolen-token handling require further design.
