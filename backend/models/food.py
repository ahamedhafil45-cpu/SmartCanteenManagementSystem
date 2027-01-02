"""
models/food.py
Data access for the food menu.
"""

from models.db import fetch_all, fetch_one, execute, scalar, cache_get, cache_set, cache_invalidate

SORTS = {
    "popular": "orders_count DESC, f.is_featured DESC, f.food_name",
    "price_low": "f.price ASC, f.food_name",
    "price_high": "f.price DESC, f.food_name",
    "name": "f.food_name ASC",
    "quick": "f.prep_time_min ASC, f.food_name",
}

_BASE = """SELECT f.*, c.category_name, c.icon AS category_icon,
                  COALESCE(sold.qty, 0) AS orders_count
           FROM food_items f
           JOIN categories c ON c.category_id = f.category_id
           LEFT JOIN (
               SELECT oi.food_id, SUM(oi.quantity) AS qty
               FROM order_items oi
               JOIN orders o ON o.order_id = oi.order_id AND o.status <> 'Cancelled'
               GROUP BY oi.food_id
           ) sold ON sold.food_id = f.food_id"""

_BASE_FAST = """SELECT f.*, c.category_name, c.icon AS category_icon, 0 AS orders_count
                FROM food_items f
                JOIN categories c ON c.category_id = f.category_id"""


class FoodModel:
    @staticmethod
    def get_all(search=None, category_id=None, veg=None, only_available=False, sort="popular"):
        if not search and not category_id and not veg:
            ck = f"menu:foods:{int(bool(only_available))}:{sort or 'popular'}"
            cached = cache_get(ck)
            if cached is not None:
                return cached
        base_query = _BASE if (sort == "popular" or not sort) else _BASE_FAST
        sql = base_query + " WHERE 1=1"
        params = []
        if search:
            sql += " AND (f.food_name LIKE %s OR f.description LIKE %s OR c.category_name LIKE %s)"
            like = f"%{search}%"
            params += [like, like, like]
        if category_id:
            sql += " AND f.category_id = %s"
            params.append(category_id)
        if veg == "veg":
            sql += " AND f.is_veg = 1"
        elif veg == "nonveg":
            sql += " AND f.is_veg = 0"
        if only_available:
            sql += " AND f.is_available = 1"
        sql += " ORDER BY " + SORTS.get(sort, SORTS["popular"])
        rows = fetch_all(sql, tuple(params))
        if not search and not category_id and not veg:
            cache_set(f"menu:foods:{int(bool(only_available))}:{sort or 'popular'}", rows, ttl=60)
        return rows

    @staticmethod
    def get_by_id(food_id):
        return fetch_one(_BASE_FAST + " WHERE f.food_id = %s", (food_id,))

    @staticmethod
    def featured(limit=6):
        ck = f"menu:featured:{limit}"
        cached = cache_get(ck)
        if cached is not None:
            return cached
        rows = fetch_all(
            _BASE + " WHERE f.is_available = 1 ORDER BY f.is_featured DESC, orders_count DESC LIMIT %s",
            (limit,),
        )
        return cache_set(ck, rows, ttl=60)

    @staticmethod
    def create(data):
        res = execute(
            """INSERT INTO food_items
               (category_id, food_name, description, price, image, is_veg, is_available,
                is_featured, prep_time_min)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (data["category_id"], data["food_name"], data["description"], data["price"],
             data["image"], data["is_veg"], data["is_available"], data["is_featured"],
             data["prep_time_min"]),
        )
        cache_invalidate("menu:")
        return res

    @staticmethod
    def update(food_id, data):
        execute(
            """UPDATE food_items SET category_id=%s, food_name=%s, description=%s, price=%s,
                      image=%s, is_veg=%s, is_available=%s, is_featured=%s, prep_time_min=%s
               WHERE food_id=%s""",
            (data["category_id"], data["food_name"], data["description"], data["price"],
             data["image"], data["is_veg"], data["is_available"], data["is_featured"],
             data["prep_time_min"], food_id),
        )
        cache_invalidate("menu:")

    @staticmethod
    def set_available(food_id, available):
        execute("UPDATE food_items SET is_available=%s WHERE food_id=%s", (1 if available else 0, food_id))
        cache_invalidate("menu:")

    @staticmethod
    def delete(food_id):
        execute("DELETE FROM food_items WHERE food_id = %s", (food_id,))
        cache_invalidate("menu:")

    @staticmethod
    def count(only_available=False):
        sql = "SELECT COUNT(*) FROM food_items"
        if only_available:
            sql += " WHERE is_available = 1"
        return scalar(sql)
