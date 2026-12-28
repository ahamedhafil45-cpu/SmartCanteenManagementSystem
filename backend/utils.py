"""
utils.py
Shared helpers: access-control decorators, CSRF protection, template filters
and small formatting utilities.
"""

import os
import secrets
import uuid
from datetime import datetime, date
from decimal import Decimal
from functools import wraps

from flask import abort, current_app, flash, redirect, request, session, url_for
from werkzeug.utils import secure_filename


# ------------------------------------------------------------------ access control
def login_required(view):
    """Send visitors who are not logged in to the login page."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def role_required(role):
    """Allow only users with the given role ('admin' or 'student')."""
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if session.get("user_role") != role:
                flash("You do not have access to that page.", "warning")
                return redirect(home_for_role(session.get("user_role")))
            return view(*args, **kwargs)
        return wrapped
    return decorator


admin_required = role_required("admin")
student_required = role_required("student")


def home_for_role(role):
    return url_for("admin.dashboard") if role == "admin" else url_for("student.dashboard")


# ------------------------------------------------------------------ CSRF
def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]


def csrf_protect():
    """before_request hook: every POST must carry the session's CSRF token."""
    if request.method != "POST":
        return None
    if request.blueprint == "workspace":      # protected by its own token
        return None
    sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
    if not sent or not secrets.compare_digest(sent, session.get("_csrf", "")):
        if request.is_json or request.headers.get("X-Requested-With") == "fetch":
            return {"ok": False, "message": "Session expired. Please refresh the page."}, 400
        flash("Your session expired. Please try again.", "warning")
        return redirect(request.referrer or url_for("main.home"))
    return None


# ------------------------------------------------------------------ files
def save_food_image(file_storage):
    """Validate and store an uploaded food photo. Returns the static-relative path."""
    if not file_storage or not file_storage.filename:
        return None
    ext = file_storage.filename.rsplit(".", 1)[-1].lower() if "." in file_storage.filename else ""
    if ext not in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]:
        raise ValueError("Please upload a PNG, JPG, WEBP or GIF image.")
    os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
    name = f"{uuid.uuid4().hex[:12]}_{secure_filename(file_storage.filename)}"
    file_storage.save(os.path.join(current_app.config["UPLOAD_FOLDER"], name))
    return f"uploads/{name}"


# ------------------------------------------------------------------ formatting
def inr(value):
    """₹60 for whole amounts, ₹60.50 otherwise."""
    value = Decimal(str(value or 0))
    if value == value.to_integral_value():
        return f"₹{int(value):,}"
    return f"₹{value:,.2f}"


def money(value):
    return f"₹{Decimal(str(value or 0)):,.2f}"


def fmt_dt(value, pattern="%d %b, %I:%M %p"):
    if not value:
        return ""
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except Exception:
            return value
    return value.strftime(pattern).replace(" 0", " ").lstrip("0")


def fmt_time(value):
    return fmt_dt(value, "%I:%M %p")


def fmt_date(value):
    if isinstance(value, (datetime, date)):
        return value.strftime("%d %b %Y")
    return value or ""


def to_float(value):
    return float(value) if isinstance(value, Decimal) else value


def jsonable(row):
    """Convert Decimals/dates in a result row so it can go through jsonify."""
    out = {}
    for k, v in row.items():
        if isinstance(v, Decimal):
            out[k] = float(v)
        elif isinstance(v, (datetime, date)):
            out[k] = v.isoformat()
        else:
            out[k] = v
    return out


def parse_int(value, default=None, minimum=None, maximum=None):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    if minimum is not None and number < minimum:
        return minimum
    if maximum is not None and number > maximum:
        return maximum
    return number


def parse_date(value, default=None):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return default


def require(condition, code=404):
    if not condition:
        abort(code)
