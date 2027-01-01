"""
routes/orders.py
Checkout and payment, order confirmation, order history, live tracking,
cancellation and re-ordering. Every page only shows the logged-in student's own orders.
"""

import re
import secrets
from datetime import datetime, timedelta

from flask import (Blueprint, abort, current_app, flash, jsonify, redirect,
                   render_template, request, session, url_for)

from models.cart import CartModel
from models.order import FLOW, OrderModel
from utils import fmt_time, student_required

orders_bp = Blueprint("orders", __name__)

UPI_REGEX = re.compile(r"^[A-Za-z0-9._-]{2,}@[A-Za-z]{2,}$")
STATUS_FILTERS = ["All", "Pending", "Preparing", "Ready", "Completed", "Cancelled"]


# ------------------------------------------------------------------ helpers
def _own_order(order_id):
    order = OrderModel.get(order_id)
    if not order or order["user_id"] != session["user_id"]:
        abort(404)
    return order


def pickup_slots():
    """Return the standard pickup slots shown on the checkout page."""
    return [
        "As soon as possible",
        "5:00 PM",
        "5:30 PM",
        "6:00 PM",
        "6:30 PM",
        "7:00 PM",
        "7:30 PM",
        "8:00 PM",
        "8:30 PM",
        "9:00 PM",
        "9:30 PM",
        "10:00 PM",
    ]


def _luhn_ok(number):
    digits = [int(d) for d in number][::-1]
    total = sum(digits[0::2]) + sum(sum(divmod(d * 2, 10)) for d in digits[1::2])
    return total % 10 == 0


def validate_payment(form):
    """Check the payment form. Returns (error, detail, txn_ref). Card numbers are never stored."""
    method = form.get("method", "")
    if method == "UPI":
        upi = form.get("upi_id", "").strip()
        if not UPI_REGEX.match(upi):
            return "Enter a valid UPI ID, for example name@upi.", None, None
        masked = upi.split("@")[0][:2] + "***@" + upi.split("@")[1]
        return None, f"UPI ID: {masked}", f"TXN{secrets.randbelow(10**10):010d}"

    if method == "Card":
        number = re.sub(r"[\s-]", "", form.get("card_number", ""))
        name = form.get("card_name", "").strip()
        expiry = form.get("card_expiry", "").strip()
        cvv = form.get("card_cvv", "").strip()
        if not name:
            return "Enter the name printed on the card.", None, None
        if not number.isdigit() or not 13 <= len(number) <= 19 or not _luhn_ok(number):
            return "That card number is not valid. Check the digits and try again.", None, None
        match = re.match(r"^(0[1-9]|1[0-2])\s*/\s*(\d{2})$", expiry)
        if not match:
            return "Enter the expiry date as MM/YY.", None, None
        now = datetime.now()
        if (2000 + int(match.group(2)), int(match.group(1))) < (now.year, now.month):
            return "This card has expired.", None, None
        if not re.match(r"^\d{3,4}$", cvv):
            return "Enter the 3 or 4 digit security code (CVV).", None, None
        if number.endswith("0002"):
            return "The bank declined this card (demo decline card). Try another card.", None, None
        return None, f"Card ending {number[-4:]}", f"TXN{secrets.randbelow(10**10):010d}"

    if method == "Cash":
        return None, "Pay cash at the counter", None

    return "Choose a payment method.", None, None


# ------------------------------------------------------------------ checkout
@orders_bp.route("/checkout", methods=["GET", "POST"])
@student_required
def checkout():
    uid = session["user_id"]
    cart = CartModel.summary(uid)
    if not cart["items"]:
        flash("Your cart is empty. Add something from the menu first.", "info")
        return redirect(url_for("student.menu"))
    if cart["has_unavailable"]:
        flash("Some items in your cart are sold out. Remove them to continue.", "warning")
        return redirect(url_for("cart.view_cart"))

    slots = pickup_slots()
    form = {"method": "UPI", "pickup_slot": slots[0], "notes": "", "upi_id": "", "card_name": ""}

    if request.method == "POST":
        submitted_key = request.form.get("idempotency_key", "").strip()
        expected_key = session.get("checkout_nonce", "")
        if submitted_key and expected_key and submitted_key != expected_key:
            flash("This order was already submitted. Check your order history.", "info")
            return redirect(url_for("orders.history"))

        form.update({k: request.form.get(k, "").strip() for k in
                     ("method", "pickup_slot", "notes", "upi_id", "card_name", "card_expiry")})
        error, detail, txn = validate_payment(request.form)
        if form["pickup_slot"] not in slots:
            error = error or "Choose one of the pickup times."
        if error:
            flash(error, "danger")
            return render_template(
                "student/checkout.html",
                cart=cart,
                slots=slots,
                form=form,
                idempotency_key=session.get("checkout_nonce") or secrets.token_hex(16),
            ), 400

        session.pop("checkout_nonce", None)
        order_id = OrderModel.create_from_cart(
            uid, cart["items"], form["method"], form["pickup_slot"], form["notes"][:250], detail, txn
        )
        return redirect(url_for("orders.confirmation", order_id=order_id))

    nonce = secrets.token_hex(16)
    session["checkout_nonce"] = nonce
    return render_template("student/checkout.html", cart=cart, slots=slots, form=form, idempotency_key=nonce)


# ------------------------------------------------------------------ customer order page
@orders_bp.route("/order", methods=["GET", "POST"])
@orders_bp.route("/orders/new", methods=["GET", "POST"])
def customer_order():
    """Customer Order Page: Fast, all-in-one menu selection, live bill, and one-click order placement."""
    from decimal import Decimal
    from models.food import FoodModel
    from models.category import CategoryModel

    slots = pickup_slots()
    all_foods = FoodModel.get_all(only_available=True, sort="popular")
    categories = CategoryModel.get_all()

    if request.method == "POST":
        if "user_id" not in session or session.get("user_role") != "student":
            flash("Please log in as a student to place an order.", "warning")
            return redirect(url_for("auth.login", next=url_for("orders.customer_order")))

        uid = session["user_id"]
        order_rows = []
        for food in all_foods:
            field_name = f"qty_{food['food_id']}"
            raw_qty = request.form.get(field_name, "0").strip()
            try:
                qty = int(raw_qty)
            except ValueError:
                qty = 0
            if qty > 0:
                qty = min(qty, current_app.config["MAX_QTY_PER_ITEM"])
                line_total = Decimal(str(food["price"])) * qty
                order_rows.append({
                    "food_id": food["food_id"],
                    "food_name": food["food_name"],
                    "price": Decimal(str(food["price"])),
                    "quantity": qty,
                    "line_total": line_total,
                })

        if not order_rows:
            cart = CartModel.summary(uid)
            if cart["items"]:
                order_rows = cart["items"]
            else:
                flash("Please select at least one dish to place your order.", "danger")
                return render_template(
                    "student/customer_order.html",
                    foods=all_foods,
                    categories=categories,
                    slots=slots,
                    form=request.form,
                )

        method = request.form.get("method", "Cash").strip()
        pickup_slot = request.form.get("pickup_slot", slots[0]).strip()
        notes = request.form.get("notes", "").strip()[:250]

        error, detail, txn = validate_payment(request.form)
        if pickup_slot not in slots:
            error = error or "Please choose a valid pickup time slot."
        if error:
            flash(error, "danger")
            return render_template(
                "student/customer_order.html",
                foods=all_foods,
                categories=categories,
                slots=slots,
                form=request.form,
            )

        order_id = OrderModel.create_from_cart(
            uid, order_rows, method, pickup_slot, notes, detail, txn
        )
        flash("Your order has been placed successfully! Here is your token slip.", "success")
        return redirect(url_for("orders.confirmation", order_id=order_id))

    return render_template(
        "student/customer_order.html",
        foods=all_foods,
        categories=categories,
        slots=slots,
        form={"method": "Cash", "pickup_slot": slots[0]},
    )


@orders_bp.route("/orders/<int:order_id>/confirmation")
@student_required
def confirmation(order_id):
    order = _own_order(order_id)
    return render_template(
        "student/confirmation.html", order=order, items=OrderModel.items(order_id),
        payment=OrderModel.payment(order_id), eta=OrderModel.queue_info(order),
    )


# ------------------------------------------------------------------ history & detail
@orders_bp.route("/orders")
@student_required
def history():
    status = request.args.get("status", "All")
    if status not in STATUS_FILTERS:
        status = "All"
    search = request.args.get("q", "").strip()
    orders = OrderModel.history(session["user_id"], status, search or None)
    return render_template("student/orders.html", orders=orders, status=status, q=search, filters=STATUS_FILTERS)


@orders_bp.route("/orders/<int:order_id>")
@student_required
def detail(order_id):
    order = _own_order(order_id)
    return render_template(
        "student/order_detail.html", order=order, items=OrderModel.items(order_id),
        payment=OrderModel.payment(order_id), timeline=OrderModel.timeline(order_id),
    )


# ------------------------------------------------------------------ tracking
def _tracking_payload(order):
    log = {row["status"]: row["changed_at"] for row in OrderModel.timeline(order["order_id"])}
    status = order["status"]
    steps = [{"name": name, "time": fmt_time(log[name]) if name in log else None, "done": name in log}
             for name in FLOW]
    return {
        "status": status,
        "steps": steps,
        "current": FLOW.index(status) if status in FLOW else -1,
        "cancelled": status == "Cancelled",
        "eta": OrderModel.queue_info(order),
        "payment_status": order["payment_status"],
        "cancel_time": fmt_time(log["Cancelled"]) if "Cancelled" in log else None,
    }


@orders_bp.route("/orders/<int:order_id>/track")
@student_required
def track(order_id):
    order = _own_order(order_id)
    return render_template(
        "student/track.html", order=order, items=OrderModel.items(order_id),
        tracking=_tracking_payload(order), flow=FLOW,
    )


@orders_bp.route("/track")
@student_required
def track_latest():
    """Sidebar shortcut: open the newest active order, or explain there is none."""
    active = OrderModel.active_for_user(session["user_id"])
    if active:
        return redirect(url_for("orders.track", order_id=active[0]["order_id"]))
    flash("You have no active orders to track. Past orders are listed here.", "info")
    return redirect(url_for("orders.history"))


@orders_bp.route("/orders/<int:order_id>/status.json")
@student_required
def status_json(order_id):
    return jsonify(_tracking_payload(_own_order(order_id)))


@orders_bp.route("/orders/<int:order_id>/cancel", methods=["POST"])
@student_required
def cancel(order_id):
    order = _own_order(order_id)
    ok, message = OrderModel.change_status(order["order_id"], "Cancelled", allowed_from=("Pending",))
    if ok and order["payment_status"] == "Paid":
        message += " Your payment will be refunded."
    flash(message if ok else "The kitchen already started this order, so it can no longer be cancelled.",
          "success" if ok else "warning")
    return redirect(request.referrer or url_for("orders.track", order_id=order_id))


@orders_bp.route("/orders/<int:order_id>/reorder", methods=["POST"])
@student_required
def reorder(order_id):
    order = _own_order(order_id)
    rows = OrderModel.reorder_rows(order["order_id"])
    for row in rows:
        CartModel.add(session["user_id"], row["food_id"], row["quantity"])
    total_lines = len(OrderModel.items(order_id))
    if not rows:
        flash("None of the items from that order are available right now.", "warning")
        return redirect(url_for("orders.history"))
    if len(rows) < total_lines:
        flash("Added the available items to your cart. A few items are sold out.", "info")
    else:
        flash("All items from that order are back in your cart.", "success")
    return redirect(url_for("cart.view_cart"))
