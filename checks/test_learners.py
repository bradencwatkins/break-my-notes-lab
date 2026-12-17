import unittest

from werkzeug.security import check_password_hash

from app.learners import get_learner_db
from checks import test_app
from checks.helpers import csrf, learner_login, login, register_learner


class LearnerTests(unittest.TestCase):
    setUp = test_app.AppTests.setUp
    tearDown = test_app.AppTests.tearDown

    def save(self, client, chapter, step, **extra):
        return client.post("/api/progress", json={"chapter": chapter, "step": step, **extra},
                           headers={"X-CSRF-Token": csrf(client)})

    def test_roles_are_buttons_and_never_authenticate_a_learner(self):
        page = self.client.get("/login")
        self.assertIn(b"Use Alice", page.data)
        self.assertIn(b"Use Bob", page.data)
        self.assertNotIn(b'type="password"', page.data)
        login(self.client, "alice")
        self.assertEqual(self.client.get("/workspace").status_code, 200)
        self.assertEqual(self.client.get("/account").status_code, 302)
        self.assertEqual(self.save(self.client, 1, 3).status_code, 401)

    def test_account_progress_survives_role_switch_and_sign_out(self):
        self.assertEqual(register_learner(self.client).status_code, 302)
        with self.client.session_transaction() as state:
            learner_id = state["learner_id"]
        login(self.client, "alice")
        self.assertEqual(self.save(self.client, 2, 3).status_code, 200)
        login(self.client, "bob")
        with self.client.session_transaction() as state:
            self.assertEqual(state["learner_id"], learner_id)
            self.assertEqual(state["user_id"], 2)
        page = self.client.get("/labs/2")
        self.assertIn(b'data-saved-step="3"', page.data)
        self.client.post("/logout", data={"csrf_token": csrf(self.client)})
        self.assertEqual(self.client.get("/account").status_code, 200)
        self.assertEqual(self.client.get("/workspace").status_code, 302)
        login(self.client, "bob")
        self.client.post("/account/logout", data={"csrf_token": csrf(self.client)})
        self.assertEqual(self.client.get("/workspace").status_code, 200)
        self.assertEqual(self.client.get("/account").status_code, 302)
        self.assertEqual(learner_login(self.client).status_code, 302)
        self.assertIn(b'data-saved-step="3"', self.client.get("/labs/2").data)

    def test_progress_is_scoped_to_authenticated_learner(self):
        register_learner(self.client)
        self.save(self.client, 3, 4)
        with self.client.session_transaction() as state:
            first_id = state["learner_id"]
        other = self.app.test_client()
        register_learner(other, "learner-two")
        login(other, "alice")
        self.assertIn(b'data-saved-step="0"', other.get("/labs/3").data)
        self.save(other, 3, 1, learner_id=first_id)
        with self.app.app_context():
            first = get_learner_db().execute("SELECT step FROM learner_progress WHERE learner_id = ? AND chapter = 3", (first_id,)).fetchone()
            self.assertEqual(first["step"], 4)
        self.assertIn(b'data-saved-step="1"', other.get("/labs/3").data)

    def test_progress_validation_csrf_and_furthest_step(self):
        register_learner(self.client)
        self.assertEqual(self.client.post("/api/progress", json={"chapter": 1, "step": 0}).status_code, 400)
        for chapter, step in [(0, 1), (7, 0), (True, 0), (2, 5), (1, -1), (1, True), (1, "1")]:
            self.assertEqual(self.save(self.client, chapter, step).status_code, 400)
        self.save(self.client, 1, 6)
        self.save(self.client, 1, 2)
        with self.app.app_context():
            row = get_learner_db().execute("SELECT step, furthest FROM learner_progress").fetchone()
            self.assertEqual((row["step"], row["furthest"]), (2, 6))

    def test_real_password_auth_and_separate_storage(self):
        self.assertEqual(register_learner(self.client).status_code, 302)
        with self.app.app_context():
            row = get_learner_db().execute("SELECT password_hash FROM learner_accounts").fetchone()
            self.assertNotEqual(row["password_hash"], "test-only-password-123")
            self.assertTrue(check_password_hash(row["password_hash"], "test-only-password-123"))
            self.assertNotEqual(self.app.config["LEARNER_DATABASE"], self.app.config["QUERY_DATABASE"])
            self.assertNotEqual(self.app.config["LEARNER_DATABASE"], self.app.config["DATABASE"])
        self.client.post("/account/logout", data={"csrf_token": csrf(self.client)})
        self.assertEqual(learner_login(self.client, password="wrong").status_code, 401)
        self.assertEqual(self.client.get("/account").status_code, 302)
        self.assertEqual(learner_login(self.client).status_code, 302)

    def test_role_choice_returns_to_requested_chapter(self):
        response = self.client.get("/labs/5")
        self.assertIn("chapter=5", response.headers["Location"])
        response = self.client.post("/lab/login", data={"role": "alice", "chapter": "5", "csrf_token": csrf(self.client)})
        self.assertEqual(response.headers["Location"], "/labs/5")
