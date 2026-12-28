"""
routes/cart.py
Cart page plus the small JSON endpoints used by the "Add" buttons.
"""

from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for, flash

from models.cart import CartModel
from models.food import FoodModel
from utils import parse_int, student_required, to_float
from flask import current_app

cart_bp = Blueprint("cart", __name__)


def _payload():
    return request.get_json(silent=True) or request.form


def _cart_json(uid, **extra):
    summary = CartModel.summary(uid)
    data = {
        "ok": True,
        "cart_count": summary["count"],
        "subtotal": to_float(summary["subtotal"]),
        "tax": to_float(summary["tax"]),
        "total": to_float(summary["total"]),
    }
    data.update(extra)
    return jsonify(data)


@cart_bp.route("/cart")
@student_required
def view_cart():
    return render_template("student/cart.html", cart=CartModel.summary(session["user_id"]))


@cart_bp.route("/cart/add", methods=["POST"])
def add():
    uid = session.get("user_id")
    if not uid or session.get("user_role") != "student":
        return jsonify(ok=False, message="Please log in as a student to add dishes to your cart.", redirect="/login"), 401
    data = _payload()
    food = FoodModel.get_by_id(parse_int(data.get("food_id"), 0))
    qty = parse_int(data.get("quantity"), 1, 1, current_app.config["MAX_QTY_PER_ITEM"])

    if not food:
        return jsonify(ok=False, message="That item is no longer on the menu."), 404
    if not food["is_available"]:
        return jsonify(ok=False, message=f"{food['food_name']} is sold out right now."), 409

    CartModel.add(uid, food["food_id"], qty)
    return _cart_json(uid, message=f"{food['food_name']} added to your cart.",
                      item_qty=CartModel.quantity_of(uid, food["food_id"]))


@cart_bp.route("/cart/update", methods=["POST"])
@student_required
def update():
    uid = session["user_id"]
    data = _payload()
    food_id = parse_int(data.get("food_id"), 0)
    qty = parse_int(data.get("quantity"), 0, 0, current_app.config["MAX_QTY_PER_ITEM"])
    CartModel.set_quantity(uid, food_id, qty)

    line_total = 0.0
    for row in CartModel.items(uid):
        if row["food_id"] == food_id:
            line_total = to_float(row["line_total"])
    return _cart_json(uid, item_qty=qty, line_total=line_total)


@cart_bp.route("/cart/remove", methods=["POST"])
@student_required
def remove():
    uid = session["user_id"]
    CartModel.remove(uid, parse_int(_payload().get("food_id"), 0))
    return _cart_json(uid, message="Item removed.")


@cart_bp.route("/cart/clear", methods=["POST"])
@student_required
def clear():
    CartModel.clear(session["user_id"])
    flash("Your cart is empty now.", "info")
    return redirect(url_for("cart.view_cart"))
