"""
models/cart.py
The shopping cart is stored in MySQL, so it follows the student across devices.
"""

from decimal import Decimal, ROUND_HALF_UP

from flask import current_app

from models.db import fetch_all, fetch_one, execute, scalar, cache_get, cache_set, cache_invalidate

TWO = Decimal("0.01")


def totals(subtotal):
    """Return (subtotal, tax, total) as 2-decimal Decimals."""
    subtotal = Decimal(str(subtotal or 0)).quantize(TWO, ROUND_HALF_UP)
    tax = (subtotal * current_app.config["TAX_RATE"]).quantize(TWO, ROUND_HALF_UP)
    return subtotal, tax, subtotal + tax


class CartModel:
    @staticmethod
    def items(user_id):
        ck = f"cart:items:{user_id}"
        cached = cache_get(ck)
        if cached is not None:
            return cached
        rows = fetch_all(
            """SELECT ci.cart_id, ci.quantity, f.food_id, f.food_name, f.price, f.image,
                      f.is_veg, f.is_available, f.prep_time_min, c.category_name,
                      (ci.quantity * f.price) AS line_total
               FROM cart_items ci
               JOIN food_items f ON f.food_id = ci.food_id
               JOIN categories c ON c.category_id = f.category_id
               WHERE ci.user_id = %s
               ORDER BY ci.added_at""",
            (user_id,),
        )
        return cache_set(ck, rows, ttl=30)

    @staticmethod
    def summary(user_id):
        rows = CartModel.items(user_id)
        subtotal = sum((r["line_total"] for r in rows if r["is_available"]), Decimal("0"))
        sub, tax, total = totals(subtotal)
        return {
            "items": rows,
            "count": sum(r["quantity"] for r in rows),
            "subtotal": sub,
            "tax": tax,
            "total": total,
            "has_unavailable": any(not r["is_available"] for r in rows),
            "prep_minutes": max((r["prep_time_min"] for r in rows), default=0),
        }

    @staticmethod
    def count(user_id):
        cached = cache_get(f"cart:items:{user_id}")
        if cached is not None:
            return sum(r["quantity"] for r in cached)
        ck = f"cart:count:{user_id}"
        c = cache_get(ck)
        if c is not None:
            return c
        val = scalar("SELECT COALESCE(SUM(quantity), 0) FROM cart_items WHERE user_id = %s", (user_id,))
        return cache_set(ck, val, ttl=30)

    @staticmethod
    def add(user_id, food_id, quantity=1):
        limit = current_app.config["MAX_QTY_PER_ITEM"]
        existing = fetch_one("SELECT quantity FROM cart_items WHERE user_id = %s AND food_id = %s", (user_id, food_id))
        if existing:
            new_qty = min(existing["quantity"] + quantity, limit)
            execute("UPDATE cart_items SET quantity = %s WHERE user_id = %s AND food_id = %s", (new_qty, user_id, food_id))
        else:
            execute("INSERT INTO cart_items (user_id, food_id, quantity) VALUES (%s, %s, %s)", (user_id, food_id, min(quantity, limit)))
        cache_invalidate(f"cart:items:{user_id}")
        cache_invalidate(f"cart:count:{user_id}")

    @staticmethod
    def set_quantity(user_id, food_id, quantity):
        if quantity <= 0:
            CartModel.remove(user_id, food_id)
            return
        execute(
            "UPDATE cart_items SET quantity=%s WHERE user_id=%s AND food_id=%s",
            (quantity, user_id, food_id),
        )
        cache_invalidate(f"cart:items:{user_id}")
        cache_invalidate(f"cart:count:{user_id}")

    @staticmethod
    def remove(user_id, food_id):
        execute("DELETE FROM cart_items WHERE user_id=%s AND food_id=%s", (user_id, food_id))
        cache_invalidate(f"cart:items:{user_id}")
        cache_invalidate(f"cart:count:{user_id}")

    @staticmethod
    def clear(user_id):
        execute("DELETE FROM cart_items WHERE user_id=%s", (user_id,))
        cache_invalidate(f"cart:items:{user_id}")
        cache_invalidate(f"cart:count:{user_id}")

    @staticmethod
    def quantity_of(user_id, food_id):
        return scalar("SELECT quantity FROM cart_items WHERE user_id=%s AND food_id=%s", (user_id, food_id))
