import re
import unittest

from app.csrf_shop import create_shop_app, HOME, CAMPUS, DEPOT, SHOP_ORIGIN
from checks import test_app
from checks.helpers import login, register_learner


class ShopTests(unittest.TestCase):
    setUp = test_app.AppTests.setUp
    tearDown = test_app.AppTests.tearDown

    def test_shop_is_separate_and_requires_its_own_session(self):
        shop = create_shop_app(self.app.config["SECRET_KEY"])
        browser = shop.test_client()
        self.assertEqual(browser.get("/shop").status_code, 401)
        self.assertEqual(browser.post("/shop/address", data={"address": DEPOT}).status_code, 401)
        browser.get("/shop/enter/alice")
        page = browser.get("/shop")
        self.assertEqual(page.status_code, 200)
        self.assertIn(HOME.encode(), page.data)
        self.assertEqual(shop.config["SESSION_COOKIE_NAME"], "parcel_demo")
        self.assertNotEqual(shop.config["SECRET_KEY"], self.app.config["SECRET_KEY"])
        self.assertNotIn("Access-Control-Allow-Origin", page.headers)
        stylesheet = browser.get("/static/scenario.css")
        self.assertEqual(stylesheet.status_code, 200)
        stylesheet.close()
        self.assertEqual(browser.get("/shop/enter/admin").status_code, 404)

    def test_real_token_form_and_protected_reset(self):
        shop = create_shop_app(self.app.config["SECRET_KEY"])
        browser = shop.test_client()
        browser.get("/shop/enter/alice")
        token = re.search(rb'name="shop_token" value="([a-f0-9]+)"', browser.get("/shop").data).group(1).decode()
        response = browser.post("/shop/address", data={"address": CAMPUS, "shop_token": token})
        self.assertEqual(response.status_code, 200)
        self.assertIn(CAMPUS.encode(), response.data)
        self.assertEqual(browser.post("/shop/reset").status_code, 403)
        self.assertEqual(browser.post("/shop/reset", data={"shop_token": token}).status_code, 302)
        self.assertIn(HOME.encode(), browser.get("/shop").data)
        self.assertEqual(browser.post("/shop/address", data={"address": "arbitrary real data", "shop_token": token}).status_code, 400)

    def test_gift_form_targets_only_the_fixed_local_shop(self):
        login(self.client, "alice")
        page = self.client.get("/labs/4")
        self.assertIn(b"Open demo shop", page.data)
        self.assertNotIn(b"Send with token", page.data)
        gift = self.client.get("/labs/4/deal")
        self.assertEqual(gift.status_code, 200)
        self.assertIn(f'action="{SHOP_ORIGIN}/shop/address"'.encode(), gift.data)
        self.assertIn(b'name="address" value="99 Parcel Depot"', gift.data)
        self.assertNotIn(b'name="shop_token"', gift.data)
        self.assertIn("form-action http://127.0.0.1:5001", gift.headers["Content-Security-Policy"])
        self.assertNotIn("http://127.0.0.1:5001", page.headers["Content-Security-Policy"])

    def test_shop_cookie_never_authenticates_a_learner(self):
        register_learner(self.client)
        shop = create_shop_app(self.app.config["SECRET_KEY"])
        browser = shop.test_client()
        browser.get("/shop/enter/alice")
        shop_cookie = browser.get_cookie("parcel_demo", path="/shop")
        outsider = self.app.test_client()
        outsider.set_cookie("session", shop_cookie.value)
        self.assertEqual(outsider.get("/account").status_code, 302)
        main_cookie = self.client.get_cookie("session")
        fresh_shop = shop.test_client()
        fresh_shop.set_cookie("parcel_demo", main_cookie.value, path="/shop")
        self.assertEqual(fresh_shop.get("/shop").status_code, 401)
