import base64
import hashlib
import re
import unittest

from checks import test_app
from checks.helpers import csrf, login, register_learner


class CourseTests(unittest.TestCase):
    setUp = test_app.AppTests.setUp
    tearDown = test_app.AppTests.tearDown

    def test_public_index_links_to_all_chapters_without_lab_access(self):
        response = self.client.get("/labs")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'aria-label="Choose a security chapter"', response.data)
        for path in ["/workspace", "/labs/2", "/labs/3", "/labs/4", "/labs/5", "/labs/6"]:
            self.assertIn(f'href="{path}"'.encode(), response.data)
        self.assertNotIn(b'id="workbook"', response.data)
        self.assertNotIn(b"BOB-PRIVATE", response.data)
        self.assertEqual(self.client.get("/").headers["Location"], "/labs")

    def test_index_shows_only_current_learners_positions(self):
        register_learner(self.client)
        self.client.post("/api/progress", json={"chapter": 3, "step": 4}, headers={"X-CSRF-Token": csrf(self.client)})
        self.assertIn(b"Resume / step 5", self.client.get("/labs").data)
        other = self.app.test_client()
        register_learner(other, "course-learner-two")
        self.assertNotIn(b"Resume / step 5", other.get("/labs").data)

    def test_preview_style_is_exactly_hash_authorized_and_sandboxed(self):
        login(self.client, "alice")
        self.client.post("/labs/3", data={"body": "A harmless message", "csrf_token": csrf(self.client)})
        preview = self.client.get("/labs/3/preview/1")
        css = re.search(rb'<style>(.*?)</style>', preview.data, re.DOTALL).group(1)
        digest = base64.b64encode(hashlib.sha256(css).digest()).decode()
        policy = preview.headers["Content-Security-Policy"]
        self.assertIn(f"style-src 'sha256-{digest}'", policy)
        self.assertNotIn("style-src 'unsafe-inline'", policy)
        self.assertIn("sandbox allow-scripts", policy)
        self.assertIn("default-src 'none'", policy)
