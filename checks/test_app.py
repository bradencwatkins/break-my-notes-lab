from pathlib import Path
import tempfile
import unittest

from app import create_app
from app.db import get_db, seed_db
from checks.helpers import csrf, login


class AppTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-only-key",
                               "DATABASE": str(Path(self.temp.name) / "notes.sqlite3")})
        with self.app.app_context():
            seed_db()
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp.cleanup()

    def test_login_and_private_index(self):
        self.assertEqual(login(self.client, "alice").status_code, 302)
        response = self.client.get("/workspace")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'href="/records/101"', response.data)
        self.assertNotIn(b'href="/records/102"', response.data)
        self.assertNotIn(b"BOB-PRIVATE", response.data)

    def test_logged_out_requests_have_no_private_content(self):
        for path in ["/workspace", "/records/101", "/records/102"]:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302)
            self.assertNotIn(b"BOB-PRIVATE", response.data)

    def test_csrf_is_required(self):
        self.assertEqual(self.client.post("/lab/login", data={"role": "alice"}).status_code, 400)
        login(self.client, "alice")
        self.assertEqual(self.client.post("/logout").status_code, 400)

    def test_unknown_lab_role(self):
        response = self.client.post("/lab/login", data={"role": "admin", "csrf_token": csrf(self.client)})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get("/workspace").status_code, 302)

    def test_logout_clears_identity(self):
        login(self.client, "alice")
        token = csrf(self.client)
        self.assertEqual(self.client.post("/logout", data={"csrf_token": token}).status_code, 302)
        self.assertEqual(self.client.get("/records/101").status_code, 302)

    def test_note_text_is_escaped(self):
        with self.app.app_context():
            get_db().execute("UPDATE notes SET body = ? WHERE id = 101", ("<script>example</script>",))
            get_db().commit()
        login(self.client, "alice")
        response = self.client.get("/records/101")
        self.assertIn(b"&lt;script&gt;example&lt;/script&gt;", response.data)
        self.assertNotIn(b"<script>example</script>", response.data)

    def test_missing_note_returns_themed_404(self):
        login(self.client, "alice")
        response = self.client.get("/records/9999")
        self.assertEqual(response.status_code, 404)
        self.assertIn(b"Record unavailable", response.data)

    def test_workbook_and_compiled_script_exist(self):
        response = self.client.get("/labs/1")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'aria-label="Lab 1 instructions"', response.data)
        script = self.client.get("/static/dist/workbook.js")
        self.assertEqual(script.status_code, 200)
        script.close()

    def test_local_response_headers(self):
        response = self.client.get("/login")
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertIn("frame-ancestors 'none'", response.headers["Content-Security-Policy"])

    def test_query_view_requires_login_and_shows_only_the_query(self):
        self.assertEqual(self.client.get("/workspace/code").status_code, 302)
        login(self.client, "alice")
        response = self.client.get("/workspace/code")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"SELECT id, owner_id, title, body FROM notes", response.data)
        self.assertIn(b'>WHERE id = ?</mark>', response.data)
        self.assertNotIn(b"def detail(note_id):", response.data)
        self.assertNotIn(b"data-code-stage", response.data)
        self.assertNotIn(b"def open_record", response.data)
        self.assertNotIn(b"BOB-PRIVATE", response.data)
        self.assertIn(b'aria-label="Lab 1 instructions"', response.data)


if __name__ == "__main__":
    unittest.main()
