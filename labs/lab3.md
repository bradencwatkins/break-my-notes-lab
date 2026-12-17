# Chapter 3 — Stored XSS

Open `/labs/3`. Shared messages are stored in the local database. Each preview is a sandboxed child document with an opaque origin, no parent DOM/cookie access, and a restrictive resource policy. Do not remove the sandbox to complete the exercise.

1. Post `Hello, Bob.`. Its preview should say **No script ran.**
2. Post this local-only demonstration:

```html
<script>document.getElementById('demo-status').textContent='Script ran';</script>
```

3. Reload, then view the board as Bob in a private window. The stored payload changes the preview to **Script ran**. Text entered by one user became code interpreted for another user.
4. Choose **View line to fix**. Remove `|safe` from the message output in `app/templates/preview.html`. Restart Python and reload.
5. The existing payload should now appear as text. **No script ran** should remain unchanged. Run `.venv\Scripts\python.exe -m checks.check_lab3` and also verify the visible browser result.

The checker inspects output escaping and sandbox policy; it does not execute JavaScript. Preserve browser screenshots for before/after evidence. Clearing messages deletes only the current user's messages, requires POST, and is CSRF protected.
