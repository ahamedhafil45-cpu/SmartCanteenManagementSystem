"""
models/order.py
Orders, order items, payments and the status timeline.

Checkout is one database transaction: order + items + payment + first status
entry are written together and the cart is cleared only if everything worked.
"""

import secrets
from decimal import Decimal

from flask import current_app

from models.cart import totals
from models.db import fetch_all, fetch_one, execute, scalar, get_connection, cache_invalidate

ACTIVE_STATUSES = ("Pending", "Preparing", "Ready")
FLOW = ["Pending", "Preparing", "Ready", "Completed"]
NEXT_STATUS = {"Pending": "Preparing", "Preparing": "Ready", "Ready": "Completed"}
NEXT_LABEL = {"Pending": "Start preparing", "Preparing": "Mark ready", "Ready": "Hand over"}
ADMIN_CANCELLABLE = ("Pending", "Preparing")

_ORDER_SELECT = """SELECT o.*, u.full_name, u.student_id, u.phone, u.department, u.email
                   FROM orders o JOIN users u ON u.user_id = o.user_id"""


class OrderModel:
    # ------------------------------------------------------------- create
    @staticmethod
    def create_from_cart(user_id, cart_rows, method, pickup_slot, notes, pay_detail, txn_ref):
        """Place an order from the cart rows. Returns the new order_id."""
        subtotal = sum((r["line_total"] for r in cart_rows), Decimal("0"))
        subtotal, tax, total = totals(subtotal)

        paid_now = method in ("UPI", "Card")
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("SELECT COALESCE(MAX(token_no), 0) + 1 AS n FROM orders WHERE DATE(created_at) = CURDATE()")
            token_no = cur.fetchone()["n"]

            cur.execute(
                """INSERT INTO orders (order_code, token_no, user_id, subtotal, tax, total, status,
                                       payment_method, payment_status, pickup_slot, notes)
                   VALUES (%s, %s, %s, %s, %s, %s, 'Pending', %s, %s, %s, %s)""",
                (f"TMP{secrets.token_hex(6)}", token_no, user_id, subtotal, tax, total, method,
                 "Paid" if paid_now else "Pending", pickup_slot, notes or None),
            )
            order_id = cur.lastrowid
            cur.execute("UPDATE orders SET order_code=%s WHERE order_id=%s", (f"SC{10000 + order_id}", order_id))

            cur.executemany(
                """INSERT INTO order_items (order_id, food_id, food_name, unit_price, quantity, line_total)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                [(order_id, r["food_id"], r["food_name"], r["price"], r["quantity"], r["line_total"])
                 for r in cart_rows],
            )
            cur.execute(
                """INSERT INTO payments (order_id, method, amount, status, transaction_ref, detail)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (order_id, method, total, "Success" if paid_now else "Pending", txn_ref, pay_detail),
            )
            cur.execute("INSERT INTO order_status_log (order_id, status) VALUES (%s, 'Pending')", (order_id,))
            cur.execute("DELETE FROM cart_items WHERE user_id = %s", (user_id,))
            conn.commit()
            cache_invalidate(f"cart:items:{user_id}")
            cache_invalidate(f"cart:count:{user_id}")
            cache_invalidate("dash:")
            cache_invalidate("menu:")
            return order_id
        except Exception:
            conn.rollback()
            raise
        finally:
            cur.close()

    # ------------------------------------------------------------- read
    @staticmethod
    def get(order_id):
        return fetch_one(_ORDER_SELECT + " WHERE o.order_id = %s", (order_id,))

    @staticmethod
    def items(order_id):
        return fetch_all(
            """SELECT oi.*, f.image, f.is_veg, f.prep_time_min
               FROM order_items oi LEFT JOIN food_items f ON f.food_id = oi.food_id
               WHERE oi.order_id = %s ORDER BY oi.order_item_id""",
            (order_id,),
        )

    @staticmethod
    def payment(order_id):
        return fetch_one("SELECT * FROM payments WHERE order_id = %s ORDER BY payment_id DESC LIMIT 1", (order_id,))

    @staticmethod
    def timeline(order_id):
        return fetch_all(
            "SELECT status, changed_at FROM order_status_log WHERE order_id = %s ORDER BY changed_at, log_id",
            (order_id,),
        )

    @staticmethod
    def history(user_id, status=None, search=None, limit=None):
        sql = """SELECT o.*,
                        (SELECT COUNT(*) FROM order_items oi WHERE oi.order_id = o.order_id) AS line_count,
                        (SELECT GROUP_CONCAT(CONCAT(oi.quantity, ' x ', oi.food_name) SEPARATOR ', ')
                         FROM order_items oi WHERE oi.order_id = o.order_id) AS summary
                 FROM orders o WHERE o.user_id = %s"""
        params = [user_id]
        if status and status != "All":
            sql += " AND o.status = %s"
            params.append(status)
        if search:
            sql += """ AND (o.order_code LIKE %s OR EXISTS (
                         SELECT 1 FROM order_items oi WHERE oi.order_id = o.order_id AND oi.food_name LIKE %s))"""
            like = f"%{search}%"
            params += [like, like]
        sql += " ORDER BY o.created_at DESC, o.order_id DESC"
        if limit is not None:
            sql += " LIMIT %s"
            params.append(int(limit))
        return fetch_all(sql, tuple(params))

    @staticmethod
    def active_for_user(user_id):
        return fetch_all(
            """SELECT o.*, (SELECT GROUP_CONCAT(CONCAT(oi.quantity, ' x ', oi.food_name) SEPARATOR ', ')
                            FROM order_items oi WHERE oi.order_id = o.order_id) AS summary
               FROM orders o
               WHERE o.user_id = %s AND o.status IN ('Pending','Preparing','Ready')
               ORDER BY o.created_at DESC""",
            (user_id,),
        )

    @staticmethod
    def user_stats(user_id):
        row = fetch_one(
            """SELECT COUNT(*) AS orders_total,
                      COALESCE(SUM(CASE WHEN status <> 'Cancelled' THEN total END), 0) AS spent,
                      COALESCE(SUM(status IN ('Pending','Preparing','Ready')), 0) AS active
               FROM orders WHERE user_id = %s""",
            (user_id,),
        )
        return row

    @staticmethod
    def favourites(user_id, limit=4):
        return fetch_all(
            """SELECT f.*, SUM(oi.quantity) AS times
               FROM order_items oi
               JOIN orders o ON o.order_id = oi.order_id AND o.status <> 'Cancelled'
               JOIN food_items f ON f.food_id = oi.food_id
               WHERE o.user_id = %s AND f.is_available = 1
               GROUP BY f.food_id ORDER BY times DESC, f.food_name LIMIT %s""",
            (user_id, limit),
        )

    @staticmethod
    def queue_info(order):
        """Estimated minutes until the order is ready, based on prep times and the queue."""
        if order["status"] not in ("Pending", "Preparing"):
            return 0
        longest = scalar(
            """SELECT MAX(COALESCE(f.prep_time_min, 8)) FROM order_items oi
               LEFT JOIN food_items f ON f.food_id = oi.food_id WHERE oi.order_id = %s""",
            (order["order_id"],), default=8,
        )
        ahead = scalar(
            """SELECT COUNT(*) FROM orders
               WHERE status IN ('Pending','Preparing') AND created_at < %s AND order_id <> %s""",
            (order["created_at"], order["order_id"]),
        )
        return int(longest) + min(int(ahead), 8) * 2

    # ------------------------------------------------------------- admin lists
    @staticmethod
    def list_all(status=None, day=None, search=None, limit=200):
        sql = _ORDER_SELECT.replace("FROM orders o", """,
                   (SELECT GROUP_CONCAT(CONCAT(oi.quantity, ' x ', oi.food_name) SEPARATOR ', ')
                    FROM order_items oi WHERE oi.order_id = o.order_id) AS summary
                   FROM orders o""") + " WHERE 1=1"
        params = []
        if status and status != "All":
            if status == "Active":
                sql += " AND o.status IN ('Pending','Preparing','Ready')"
            else:
                sql += " AND o.status = %s"
                params.append(status)
        if day:
            sql += " AND DATE(o.created_at) = %s"
            params.append(day)
        if search:
            sql += " AND (o.order_code LIKE %s OR u.full_name LIKE %s OR u.student_id LIKE %s OR CAST(o.token_no AS CHAR) = %s)"
            like = f"%{search}%"
            params += [like, like, like, search.lstrip("#")]
        sql += " ORDER BY FIELD(o.status,'Pending','Preparing','Ready','Completed','Cancelled'), o.created_at DESC LIMIT %s"
        params.append(limit)
        return fetch_all(sql, tuple(params))

    @staticmethod
    def status_counts(day=None):
        sql = "SELECT status, COUNT(*) AS n FROM orders"
        params = []
        if day:
            sql += " WHERE DATE(created_at) = %s"
            params.append(day)
        sql += " GROUP BY status"
        counts = {r["status"]: r["n"] for r in fetch_all(sql, tuple(params))}
        counts["All"] = sum(counts.values())
        counts["Active"] = sum(counts.get(s, 0) for s in ACTIVE_STATUSES)
        return counts

    # ------------------------------------------------------------- status changes
    @staticmethod
    def change_status(order_id, new_status, allowed_from=None):
        """Move an order to a new status, keep the payment and timeline in sync.

        Returns (ok, message).
        """
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("SELECT * FROM orders WHERE order_id = %s FOR UPDATE", (order_id,))
            order = cur.fetchone()
            if not order:
                return False, "Order not found."
            current = order["status"]
            if current == new_status:
                return False, f"Order is already {new_status.lower()}."
            if allowed_from is not None and current not in allowed_from:
                return False, f"A {current.lower()} order cannot be changed to {new_status.lower()}."

            if new_status == "Cancelled":
                if current not in ADMIN_CANCELLABLE:
                    return False, f"A {current.lower()} order cannot be cancelled."
                pay_status = "Refunded" if order["payment_status"] == "Paid" else "Cancelled"
                pay_row = "Refunded" if order["payment_status"] == "Paid" else "Cancelled"
                cur.execute("UPDATE orders SET status=%s, payment_status=%s WHERE order_id=%s",
                            (new_status, pay_status, order_id))
                cur.execute("UPDATE payments SET status=%s WHERE order_id=%s", (pay_row, order_id))
            elif new_status == NEXT_STATUS.get(current):
                if new_status == "Completed" and order["payment_status"] == "Pending":
                    # Cash orders are settled at the counter when the food is handed over.
                    cur.execute("UPDATE orders SET status=%s, payment_status='Paid' WHERE order_id=%s",
                                (new_status, order_id))
                    cur.execute(
                        "UPDATE payments SET status='Success', transaction_ref=%s WHERE order_id=%s",
                        (f"CASH{order_id:06d}", order_id),
                    )
                else:
                    cur.execute("UPDATE orders SET status=%s WHERE order_id=%s", (new_status, order_id))
            else:
                return False, f"An order cannot move from {current.lower()} to {new_status.lower()}."

            cur.execute("INSERT INTO order_status_log (order_id, status) VALUES (%s, %s)", (order_id, new_status))
            conn.commit()
            cache_invalidate("dash:")
            return True, f"Order {order['order_code']} is now {new_status.lower()}."
        except Exception:
            conn.rollback()
            raise
        finally:
            cur.close()

    @staticmethod
    def mark_paid(order_id):
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("SELECT * FROM orders WHERE order_id = %s FOR UPDATE", (order_id,))
            order = cur.fetchone()
            if not order or order["status"] == "Cancelled" or order["payment_status"] != "Pending":
                return False, "This order has no pending payment."
            cur.execute("UPDATE orders SET payment_status='Paid' WHERE order_id=%s", (order_id,))
            cur.execute("UPDATE payments SET status='Success', transaction_ref=%s WHERE order_id=%s",
                        (f"CASH{order_id:06d}", order_id))
            conn.commit()
            cache_invalidate("dash:")
            return True, f"Payment received for {order['order_code']}."
        except Exception:
            conn.rollback()
            raise
        finally:
            cur.close()

    @staticmethod
    def reorder_rows(order_id):
        """Items of an old order that can still be ordered, as (food_id, quantity)."""
        return fetch_all(
            """SELECT oi.food_id, oi.quantity FROM order_items oi
               JOIN food_items f ON f.food_id = oi.food_id AND f.is_available = 1
               WHERE oi.order_id = %s""",
            (order_id,),
        )
