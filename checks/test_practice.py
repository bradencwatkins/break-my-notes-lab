import unittest

from checks import test_app
from checks.helpers import csrf, login


class PracticeTests(unittest.TestCase):
    setUp = test_app.AppTests.setUp
    tearDown = test_app.AppTests.tearDown

    def test_new_chapters_require_login_and_keep_real_csrf(self):
        for chapter in [4, 5, 6]:
            self.assertEqual(self.client.get(f"/labs/{chapter}").status_code, 302)
            self.assertEqual(self.client.get(f"/labs/{chapter}/code").status_code, 302)
        login(self.client, "alice")
        for chapter in [4, 5, 6]:
            page = self.client.get(f"/labs/{chapter}")
            self.assertEqual(page.status_code, 200)
            self.assertIn(f'data-chapter="{chapter}"'.encode(), page.data)
            self.assertNotIn("unsafe-inline", page.headers["Content-Security-Policy"])
            self.assertEqual(self.client.post(f"/labs/{chapter}", data={"action": "create"}).status_code, 400)
            code = self.client.get(f"/labs/{chapter}/code")
            self.assertEqual(code.status_code, 200)
            self.assertIn(b"app/practice.py", code.data)

    def test_logs_are_owner_scoped(self):
        login(self.client, "alice")
        self.client.post("/labs/6", data={"csrf_token": csrf(self.client), "action": "create"})
        bob = self.app.test_client()
        login(bob, "bob")
        bob.post("/labs/6", data={"csrf_token": csrf(bob), "action": "tamper"})
        self.assertNotIn(b"demo purchase", bob.get("/labs/6").data)
        self.assertIn(b"100", self.client.get("/labs/6").data)

    def test_demo_tokens_do_not_authenticate_the_real_site(self):
        login(self.client, "alice")
        self.client.post("/labs/5", data={"csrf_token": csrf(self.client), "action": "fresh"})
        with self.client.session_transaction() as state:
            token = state["lab5_token"]
        anonymous = self.app.test_client()
        anonymous.set_cookie("session", token)
        self.assertEqual(anonymous.get("/workspace").status_code, 302)
        self.assertEqual(anonymous.get("/labs/5").status_code, 302)
