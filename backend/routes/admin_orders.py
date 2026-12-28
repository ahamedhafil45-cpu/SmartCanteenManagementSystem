"""
routes/admin_orders.py
Admin: manage student orders (queue, status updates, payments).
"""

from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

from models.order import NEXT_LABEL, NEXT_STATUS, OrderModel, FLOW
from utils import admin_required, parse_date

admin_orders_bp = Blueprint("admin_orders", __name__, url_prefix="/admin")

FILTERS = ["Active", "All", "Pending", "Preparing", "Ready", "Completed", "Cancelled"]


@admin_orders_bp.route("/orders")
@admin_required
def orders():
    status = request.args.get("status", "Active")
    if status not in FILTERS:
        status = "Active"
    q = request.args.get("q", "").strip()
    day = parse_date(request.args.get("date"))
    rows = OrderModel.list_all(status, day, q or None)
    return render_template(
        "admin/orders.html", orders=rows, status=status, q=q, day=day, filters=FILTERS,
        counts=OrderModel.status_counts(day), next_label=NEXT_LABEL, today=date.today(),
    )


@admin_orders_bp.route("/orders/<int:order_id>")
@admin_required
def order_detail(order_id):
    order = OrderModel.get(order_id)
    if not order:
        flash("That order does not exist.", "warning")
        return redirect(url_for("admin_orders.orders"))
    return render_template(
        "admin/order_detail.html", order=order, items=OrderModel.items(order_id),
        payment=OrderModel.payment(order_id), timeline=OrderModel.timeline(order_id),
        next_label=NEXT_LABEL, flow=FLOW,
    )


@admin_orders_bp.route("/orders/<int:order_id>/status", methods=["POST"])
@admin_required
def order_status(order_id):
    order = OrderModel.get(order_id)
    action = request.form.get("action", "")
    if not order:
        flash("That order does not exist.", "warning")
    elif action == "next":
        target = NEXT_STATUS.get(order["status"])
        if target:
            ok, message = OrderModel.change_status(order_id, target, allowed_from=(order["status"],))
            flash(message, "success" if ok else "warning")
        else:
            flash("This order is already closed.", "warning")
    elif action == "cancel":
        ok, message = OrderModel.change_status(order_id, "Cancelled")
        flash(message, "success" if ok else "warning")
    else:
        flash("Unknown action.", "warning")
    return redirect(request.referrer or url_for("admin_orders.orders"))


@admin_orders_bp.route("/orders/<int:order_id>/paid", methods=["POST"])
@admin_required
def order_paid(order_id):
    ok, message = OrderModel.mark_paid(order_id)
    flash(message, "success" if ok else "warning")
    return redirect(request.referrer or url_for("admin_orders.order_detail", order_id=order_id))
