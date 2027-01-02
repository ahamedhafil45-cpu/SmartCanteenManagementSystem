"""
app.py
Entry point of the Smart Canteen Management System (Flask).

Run with:
    python app.py
then open http://localhost:5050   (developer workspace: http://localhost:5050/workspace)
"""

import os
from datetime import datetime

from flask import Flask, g, session

from config import Config
from models.db import close_connection
import utils

# ---------------------------------------------------------------- app + MySQL
app = Flask(
    __name__,
    template_folder="../frontend/templates",
    static_folder="../frontend/static",
)
app.config.from_object(Config)
_is_debug = os.environ.get("FLASK_DEBUG", "1") == "1"
app.config["TEMPLATES_AUTO_RELOAD"] = _is_debug
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 60 * 60 * 24 * 7  # 7 days static cache
app.jinja_env.auto_reload = _is_debug


@app.teardown_appcontext
def teardown_database(_error=None):
    close_connection(_error)

# ---------------------------------------------------------------- blueprints
from routes.main import main_bp                      # noqa: E402
from routes.auth import auth_bp                      # noqa: E402
from routes.student import student_bp                # noqa: E402
from routes.cart import cart_bp                      # noqa: E402
from routes.orders import orders_bp                  # noqa: E402
from routes.admin import admin_bp                    # noqa: E402
from routes.admin_foods import admin_foods_bp        # noqa: E402
from routes.admin_orders import admin_orders_bp      # noqa: E402
from routes.admin_reports import admin_reports_bp    # noqa: E402
from routes.workspace import workspace_bp            # noqa: E402

for blueprint in (main_bp, auth_bp, student_bp, cart_bp, orders_bp, admin_bp,
                  admin_foods_bp, admin_orders_bp, admin_reports_bp, workspace_bp):
    app.register_blueprint(blueprint)

app.before_request(utils.csrf_protect)

# ---------------------------------------------------------------- templates
app.jinja_env.filters.update(
    inr=utils.inr, money=utils.money, dt=utils.fmt_dt, tm=utils.fmt_time, dmy=utils.fmt_date,
)
app.jinja_env.globals["csrf_token"] = utils.csrf_token


@app.context_processor
def inject_globals():
    """Values every template can use: who is logged in, cart size, canteen status."""
    from models.cart import CartModel
    from models.db import get_db_info

    now = datetime.now()
    cfg = app.config
    opens = now.replace(hour=cfg["CANTEEN_OPEN"][0], minute=cfg["CANTEEN_OPEN"][1], second=0, microsecond=0)
    closes = now.replace(hour=cfg["CANTEEN_CLOSE"][0], minute=cfg["CANTEEN_CLOSE"][1], second=0, microsecond=0)

    cart_count = 0
    if session.get("user_role") == "student":
        cached_count = getattr(g, "_cart_count", None)
        if cached_count is not None:
            cart_count = cached_count
        else:
            try:
                cart_count = int(CartModel.count(session["user_id"]))
                g._cart_count = cart_count
            except Exception:        # database down: keep the page rendering
                cart_count = 0
    return {
        "current_user_name": session.get("user_name"),
        "current_user_email": session.get("user_email"),
        "current_user_role": session.get("user_role"),
        "cart_count": cart_count,
        "canteen_name": cfg["CANTEEN_NAME"],
        "canteen_is_open": opens <= now <= closes,
        "canteen_hours": "8:00 AM to 5:30 PM",
        "tax_label": cfg["TAX_LABEL"],
        "workspace_enabled": cfg["ENABLE_WORKSPACE"],
        "db_engine": get_db_info(),
        "now": now,
    }


@app.after_request
def no_cache_for_dynamic_pages(response):
    """Keeps the live preview honest: dynamic pages are never served from cache."""
    if not response.direct_passthrough and response.mimetype == "text/html":
        response.headers["Cache-Control"] = "no-store"
    return response


if __name__ == "__main__":
    app.run(
        debug=os.environ.get("FLASK_DEBUG", "1") == "1",
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5050")),
    )
