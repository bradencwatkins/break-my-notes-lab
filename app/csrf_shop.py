"""Fixed localhost-only CSRF training shop; no learner accounts or real orders."""
import hashlib
import hmac
import secrets

from flask import Flask, abort, redirect, render_template, request, session, url_for

from .practice import demo_form_valid

SHOP_ORIGIN = "http://127.0.0.1:5001"
LAB_ORIGIN = "http://127.0.0.1:5000"
HOME = "12 Maple Walk"
CAMPUS = "48 Campus Way"
DEPOT = "99 Parcel Depot"


def create_shop_app(main_key):
    shop = Flask(__name__, template_folder="templates", static_folder="static")
    shop.config.update(
        SECRET_KEY=hmac.new(main_key.encode(), b"csrf-training-shop-only", hashlib.sha256).hexdigest(),
        SESSION_COOKIE_NAME="parcel_demo",
        SESSION_COOKIE_PATH="/shop",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        TRUSTED_HOSTS=["127.0.0.1", "localhost"],
        MAX_CONTENT_LENGTH=4096,
    )

    @shop.context_processor
    def shop_context():
        return {"lab_origin": LAB_ORIGIN, "home_address": HOME, "campus_address": CAMPUS}

    @shop.after_request
    def headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'none'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
        return response

    def require_shop_session():
        if session.get("shop_role") not in {"alice", "bob"}:
            abort(401, description="Open the demo shop from Chapter 4 first.")

    @shop.get("/shop/enter/<role>")
    def enter(role):
        if role not in {"alice", "bob"}:
            abort(404)
        # Explicit fixture selection, not real authentication. Existing evidence is preserved.
        if session.get("shop_role") != role:
            session.clear()
            session.update(shop_role=role, address=HOME, shop_token=secrets.token_hex(24))
        return redirect(url_for("account"))

    @shop.get("/shop")
    def account():
        require_shop_session()
        return render_template("shop.html", role=session["shop_role"], address=session["address"],
                               shop_token=session["shop_token"], result=None)

    @shop.post("/shop/address")
    def update_address():
        require_shop_session()
        address = request.form.get("address", "")
        if address not in {HOME, CAMPUS, DEPOT}:
            abort(400, description="Use a fictional address provided by the exercise.")
        token = request.form.get("shop_token", "")
        accepted = demo_form_valid(token, session["shop_token"])
        previous = session["address"]
        if accepted:
            session["address"] = address
        return render_template("shop.html", role=session["shop_role"], address=session["address"],
                               shop_token=session["shop_token"], result={"accepted": accepted,
                               "previous": previous, "token_present": bool(token)}), 200 if accepted else 403

    @shop.post("/shop/reset")
    def reset():
        require_shop_session()
        token = request.form.get("shop_token", "")
        # Reset is always protected, independently of the deliberately broken update check.
        if not token or not hmac.compare_digest(token, session["shop_token"]):
            abort(403)
        session["address"] = HOME
        return redirect(url_for("account"))

    return shop
