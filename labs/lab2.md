# Chapter 2 — SQL injection

Open `/labs/2` and choose Use Alice on the lab role page. The chapter uses a separate SQLite file containing only fictional search records. It has no users, password hashes, or Lab 1 notes; searches open it read-only.

1. Search for `plan`. Normal results contain only Alice's records.
2. Search for `'`, then `' OR 1=1 -- ` (including the trailing space). The first changes SQL syntax; the second exposes Bob's fictional result on the vulnerable baseline.
3. The query contains an ownership condition, but interpolating untrusted text lets the input alter its logic.
4. Choose **View query to fix**. In `app/chapters.py`, parameterize both the owner ID and LIKE pattern; pass their values separately to `execute()`. Restart Python.
5. Repeat both searches. Ordinary searches should still work, while the injection must not expose Bob's record. Run `.venv\Scripts\python.exe -m checks.check_lab2` and keep the real result.

`--baseline` confirms the deliberate flaw; it is not a security pass. The ordinary verifier is expected to fail until the source is repaired.
