"""
routes/student.py
Student dashboard and the menu page.
"""

from flask import Blueprint, render_template, request, session

from models.cart import CartModel
from models.category import CategoryModel
from models.food import FoodModel
from models.order import OrderModel
from utils import parse_int, student_required

student_bp = Blueprint("student", __name__)


@student_bp.route("/student/dashboard")
@student_required
def dashboard():
    uid = session["user_id"]
    active = OrderModel.active_for_user(uid)
    for order in active:
        order["eta"] = OrderModel.queue_info(order)
    recent = OrderModel.history(uid)[:5]
    return render_template(
        "student/dashboard.html",
        stats=OrderModel.user_stats(uid),
        active_orders=active,
        recent_orders=recent,
        favourites=OrderModel.favourites(uid, 4),
        picks=FoodModel.featured(4),
        categories=CategoryModel.get_all(),
        cart_total_items=CartModel.count(uid),
    )


@student_bp.route("/menu")
@student_required
def menu():
    uid = session["user_id"]
    search = request.args.get("q", "").strip()
    category_id = parse_int(request.args.get("category"))
    veg = request.args.get("diet", "")
    sort = request.args.get("sort", "popular")

    foods = FoodModel.get_all(search or None, category_id, veg or None, only_available=False, sort=sort)
    cart_qty = {r["food_id"]: r["quantity"] for r in CartModel.items(uid)}
    return render_template(
        "student/menu.html",
        foods=foods,
        categories=CategoryModel.get_all(),
        cart_qty=cart_qty,
        q=search, category_id=category_id, diet=veg, sort=sort,
    )
