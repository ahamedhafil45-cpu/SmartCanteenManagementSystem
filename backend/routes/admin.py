"""
routes/admin.py
Admin dashboard.
"""

import os
from datetime import date, timedelta

from flask import Blueprint, current_app, render_template, request

from models.db import fetch_all, get_db_info, cache_get, cache_set
from models.food import FoodModel
from models.order import OrderModel
from models.report import ReportModel
from models.user import UserModel
from utils import admin_required

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/admin")
@admin_bp.route("/admin/dashboard")
@admin_required
def dashboard():
    today = date.today()
    ck = f"dash:admin:{today.isoformat()}"
    ctx = cache_get(ck)
    if ctx is None:
        ctx = {
            "summary": ReportModel.summary(today),
            "counts": OrderModel.status_counts(today),
            "queue": OrderModel.list_all(status="Active", day=today, limit=8),
            "recent": OrderModel.list_all(day=today, limit=6),
            "series": ReportModel.series(7, today),
            "hourly": ReportModel.hourly(today),
            "top_items": ReportModel.top_items_range(today - timedelta(days=6), today, 5),
            "categories": ReportModel.by_category_range(today - timedelta(days=6), today),
            "menu_total": FoodModel.count(),
            "menu_available": FoodModel.count(only_available=True),
            "students": UserModel.count_students(),
            "today": today,
        }
        cache_set(ck, ctx, ttl=20)
    return render_template("admin/dashboard.html", **ctx)


@admin_bp.route("/admin/messages")
@admin_required
def messages():
    from models.contact import ContactModel
    items = ContactModel.get_all(100)
    return render_template("admin/messages.html", messages=items)


_DB_TABLES = [
    {
        "name": "users",
        "pk": "user_id",
        "fk": "—",
        "desc": "Registered students and canteen administrators with role-based access.",
        "sql": "SELECT user_id, username, email, full_name, role, student_id, phone, department, is_active, created_at FROM users ORDER BY user_id",
    },
    {
        "name": "categories",
        "pk": "category_id",
        "fk": "—",
        "desc": "Menu categories (Breakfast, Meals & Biryani, Fast Food, Snacks, Beverages, Desserts).",
        "sql": "SELECT category_id, category_name, description, icon, created_at FROM categories ORDER BY category_id",
    },
    {
        "name": "food_items",
        "pk": "food_id",
        "fk": "category_id → categories(category_id)",
        "desc": "Complete food catalog with pricing, dietary type, availability, and prep time.",
        "sql": "SELECT food_id, category_id, food_name, price, is_veg, is_available, is_featured, prep_time_min, image FROM food_items ORDER BY food_id",
    },
    {
        "name": "orders",
        "pk": "order_id",
        "fk": "user_id → users(user_id)",
        "desc": "Customer orders with daily token numbers, GST totals, payment method, and live status.",
        "sql": "SELECT order_id, order_code, token_no, user_id, subtotal, tax, total, status, payment_method, payment_status, pickup_slot, created_at FROM orders ORDER BY order_id DESC",
    },
    {
        "name": "order_items",
        "pk": "order_item_id",
        "fk": "order_id → orders(order_id), food_id → food_items(food_id)",
        "desc": "Line items belonging to each customer order with unit price and quantity.",
        "sql": "SELECT order_item_id, order_id, food_id, food_name, unit_price, quantity, line_total FROM order_items ORDER BY order_item_id DESC",
    },
    {
        "name": "payments",
        "pk": "payment_id",
        "fk": "order_id → orders(order_id)",
        "desc": "Payment transactions (UPI, Card, Cash) with transaction references and status.",
        "sql": "SELECT payment_id, order_id, method, amount, status, transaction_ref, detail, created_at FROM payments ORDER BY payment_id DESC",
    },
    {
        "name": "cart_items",
        "pk": "cart_id",
        "fk": "user_id → users(user_id), food_id → food_items(food_id)",
        "desc": "Persistent shopping cart items stored per logged-in student.",
        "sql": "SELECT cart_id, user_id, food_id, quantity, added_at FROM cart_items ORDER BY cart_id DESC",
    },
    {
        "name": "order_status_log",
        "pk": "log_id",
        "fk": "order_id → orders(order_id)",
        "desc": "Timestamped audit log of kitchen status transitions (Pending → Preparing → Ready → Completed).",
        "sql": "SELECT log_id, order_id, status, changed_at FROM order_status_log ORDER BY log_id DESC LIMIT 100",
    },
    {
        "name": "contact_messages",
        "pk": "message_id",
        "fk": "—",
        "desc": "Feedback and inquiries submitted via the Contact Us page.",
        "sql": "SELECT message_id, name, email, phone, subject, message, created_at FROM contact_messages ORDER BY message_id DESC",
    },
]


@admin_bp.route("/database")
@admin_bp.route("/admin/database")
def database_explorer():
    selected = request.args.get("table", "food_items")
    valid_names = {t["name"] for t in _DB_TABLES}
    if selected not in valid_names and selected != "schema_sql":
        selected = "food_items"

    tables_data = []
    total_rows = 0
    active_table = None
    for meta in _DB_TABLES:
        rows = fetch_all(meta["sql"])
        cols = list(rows[0].keys()) if rows else [c.strip().split()[-1] for c in meta["sql"].split("FROM")[0].replace("SELECT", "").split(",")]
        entry = {
            "name": meta["name"],
            "pk": meta["pk"],
            "fk": meta["fk"],
            "desc": meta["desc"],
            "sql": meta["sql"],
            "count": len(rows),
            "columns": cols,
            "rows": rows,
        }
        total_rows += len(rows)
        tables_data.append(entry)
        if meta["name"] == selected:
            active_table = entry

    schema_sql = ""
    root = current_app.config["PROJECT_ROOT"]
    for candidate in (os.path.join(root, "database.sql"), os.path.join(os.path.dirname(root), "database.sql")):
        if os.path.isfile(candidate):
            with open(candidate, "r", encoding="utf-8", errors="replace") as fh:
                schema_sql = fh.read()
            break

    return render_template(
        "admin/database.html",
        tables=tables_data,
        active_table=active_table,
        selected=selected,
        total_rows=total_rows,
        schema_sql=schema_sql,
        db_name=current_app.config.get("MYSQL_DB", "smart_canteen"),
        db_host=current_app.config.get("MYSQL_HOST", "127.0.0.1"),
        db_port=current_app.config.get("MYSQL_PORT", 3306),
        db_engine_label=get_db_info(),
    )
