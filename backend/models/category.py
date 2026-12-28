"""
models/category.py
Data access for food categories.
"""

from models.db import fetch_all, fetch_one, execute, scalar


class CategoryModel:
    @staticmethod
    def get_all():
        return fetch_all(
            """SELECT c.*, COUNT(f.food_id) AS item_count
               FROM categories c
               LEFT JOIN food_items f ON f.category_id = c.category_id
               GROUP BY c.category_id
               ORDER BY c.category_id"""
        )

    @staticmethod
    def get_by_id(category_id):
        return fetch_one("SELECT * FROM categories WHERE category_id = %s", (category_id,))

    @staticmethod
    def get_by_name(name):
        return fetch_one("SELECT * FROM categories WHERE category_name = %s", (name,))

    @staticmethod
    def create(name, description, icon):
        return execute(
            "INSERT INTO categories (category_name, description, icon) VALUES (%s, %s, %s)",
            (name, description or None, icon or "fa-utensils"),
        )

    @staticmethod
    def update(category_id, name, description, icon):
        execute(
            "UPDATE categories SET category_name=%s, description=%s, icon=%s WHERE category_id=%s",
            (name, description or None, icon or "fa-utensils", category_id),
        )

    @staticmethod
    def item_count(category_id):
        return scalar("SELECT COUNT(*) FROM food_items WHERE category_id = %s", (category_id,))

    @staticmethod
    def delete(category_id):
        execute("DELETE FROM categories WHERE category_id = %s", (category_id,))
