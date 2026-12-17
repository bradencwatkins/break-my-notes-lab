from unittest.mock import patch
import unittest
import html

from checks.helpers import csrf, login, register_learner, learner_login
from checks import test_app


class SecurityTests(unittest.TestCase):
    setUp = test_app.AppTests.setUp
    tearDown = test_app.AppTests.tearDown

    def test_login_budget_and_expiration(self):
        register_learner(self.client)
        self.client.post("/account/logout", data={"csrf_token": csrf(self.client)})
        token = csrf(self.client)
        for _ in range(5):
            response = self.client.post("/account/login", data={"username": "learner-one", "password": "wrong", "csrf_token": token})
            self.assertEqual(response.status_code, 401)
        response = learner_login(self.client)
        self.assertEqual(response.status_code, 429)
        self.assertGreater(int(response.headers["Retry-After"]), 0)
        with patch.dict(self.app.config, {"LOGIN_WINDOW_SECONDS": 0}):
            self.assertEqual(learner_login(self.client).status_code, 302)
        login(self.client, "alice")
        with self.client.session_transaction() as session:
            self.assertTrue(session.permanent)
            session["learner_authenticated_at"] = 0
        self.assertEqual(self.client.get("/account").status_code, 302)
        self.assertEqual(self.client.get("/workspace").status_code, 200)

    def test_host_and_preview_boundaries(self):
        self.assertEqual(self.client.get("/login", base_url="http://untrusted.example").status_code, 400)
        login(self.client, "alice")
        self.client.post("/labs/3", data={"body": "<script>example</script>", "csrf_token": csrf(self.client)})
        preview = self.client.get("/labs/3/preview/1")
        self.assertEqual(preview.status_code, 200)
        self.assertIn("sandbox allow-scripts", preview.headers["Content-Security-Policy"])
        self.assertIn("default-src 'none'", preview.headers["Content-Security-Policy"])
        for path in ["/workspace", "/labs/2", "/labs/3", "/labs/3/code"]:
            response = self.client.get(path)
            self.assertNotIn("unsafe-inline", response.headers["Content-Security-Policy"])
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")

    def test_post_boundaries_and_owner_clear(self):
        login(self.client, "alice")
        self.assertEqual(self.client.post("/labs/3", data={"body": "test"}).status_code, 400)
        self.client.post("/labs/3", data={"body": "Alice's shared message", "csrf_token": csrf(self.client)})
        bob = self.app.test_client()
        login(bob, "bob")
        bob.post("/labs/3/clear", data={"csrf_token": csrf(bob)})
        self.assertIn("Alice's shared message", html.unescape(bob.get("/labs/3/preview/1").data.decode()))
        self.assertEqual(self.client.post("/labs/3", data={"body": "x" * 1001, "csrf_token": csrf(self.client)}).status_code, 400)

    def test_new_chapter_code_and_read_only_search_database(self):
        login(self.client, "alice")
        for chapter in [2, 3]:
            response = self.client.get(f"/labs/{chapter}/code")
            self.assertEqual(response.status_code, 200)
            self.assertIn(f'data-chapter="{chapter}"'.encode(), response.data)
        response = self.client.get("/labs/2", query_string={"q": "' UNION SELECT id,username,password_hash FROM users -- "})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b"BOB-SEARCH-PRIVATE", response.data)
        self.assertNotIn(b"scrypt:", response.data)
