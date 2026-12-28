"""
models/report.py
Sales numbers for the admin dashboard and the daily sales report.
Revenue counts every order that was not cancelled.
"""

from datetime import date, timedelta

from models.db import fetch_all, fetch_one, scalar

NOT_CANCELLED = "o.status <> 'Cancelled'"


class ReportModel:
    @staticmethod
    def summary(day):
        row = fetch_one(
            f"""SELECT COUNT(*) AS orders,
                       COALESCE(SUM(o.total), 0) AS revenue,
                       COALESCE(SUM(o.tax), 0) AS tax,
                       COALESCE(SUM(o.subtotal), 0) AS net_sales,
                       COALESCE(AVG(o.total), 0) AS avg_order,
                       COUNT(DISTINCT o.user_id) AS customers
                FROM orders o WHERE DATE(o.created_at) = %s AND {NOT_CANCELLED}""",
            (day,),
        )
        row["items_sold"] = scalar(
            f"""SELECT COALESCE(SUM(oi.quantity), 0) FROM order_items oi
                JOIN orders o ON o.order_id = oi.order_id
                WHERE DATE(o.created_at) = %s AND {NOT_CANCELLED}""",
            (day,),
        )
        row["cancelled"] = scalar(
            "SELECT COUNT(*) FROM orders WHERE DATE(created_at) = %s AND status = 'Cancelled'", (day,)
        )
        row["pending_cash"] = scalar(
            f"""SELECT COALESCE(SUM(o.total), 0) FROM orders o
                WHERE DATE(o.created_at) = %s AND {NOT_CANCELLED} AND o.payment_status = 'Pending'""",
            (day,),
        )
        previous = scalar(
            f"SELECT COALESCE(SUM(o.total), 0) FROM orders o WHERE DATE(o.created_at) = %s AND {NOT_CANCELLED}",
            (day - timedelta(days=1),),
        )
        row["previous_revenue"] = previous
        row["change_pct"] = round((float(row["revenue"]) - float(previous)) / float(previous) * 100, 1) if previous else None
        return row

    @staticmethod
    def hourly(day, start=8, end=18):
        rows = fetch_all(
            f"""SELECT HOUR(o.created_at) AS h, COUNT(*) AS orders, SUM(o.total) AS revenue
                FROM orders o WHERE DATE(o.created_at) = %s AND {NOT_CANCELLED} GROUP BY h""",
            (day,),
        )
        by_hour = {r["h"]: r for r in rows}
        out = []
        for h in range(start, end + 1):
            r = by_hour.get(h)
            label = f"{h if h <= 12 else h - 12} {'AM' if h < 12 else 'PM'}"
            out.append({"hour": label, "orders": int(r["orders"]) if r else 0,
                        "revenue": float(r["revenue"]) if r else 0.0})
        return out

    @staticmethod
    def top_items(day, limit=8):
        return fetch_all(
            f"""SELECT oi.food_name, SUM(oi.quantity) AS qty, SUM(oi.line_total) AS revenue, f.image
                FROM order_items oi
                JOIN orders o ON o.order_id = oi.order_id
                LEFT JOIN food_items f ON f.food_id = oi.food_id
                WHERE DATE(o.created_at) = %s AND {NOT_CANCELLED}
                GROUP BY oi.food_name, f.image ORDER BY qty DESC, revenue DESC LIMIT %s""",
            (day, limit),
        )

    @staticmethod
    def top_items_range(start, end, limit=5):
        return fetch_all(
            f"""SELECT oi.food_name, SUM(oi.quantity) AS qty, SUM(oi.line_total) AS revenue, f.image
                FROM order_items oi
                JOIN orders o ON o.order_id = oi.order_id
                LEFT JOIN food_items f ON f.food_id = oi.food_id
                WHERE DATE(o.created_at) BETWEEN %s AND %s AND {NOT_CANCELLED}
                GROUP BY oi.food_name, f.image ORDER BY qty DESC LIMIT %s""",
            (start, end, limit),
        )

    @staticmethod
    def by_category(day):
        return fetch_all(
            f"""SELECT COALESCE(c.category_name, 'Other') AS category, SUM(oi.quantity) AS qty,
                       SUM(oi.line_total) AS revenue
                FROM order_items oi
                JOIN orders o ON o.order_id = oi.order_id
                LEFT JOIN food_items f ON f.food_id = oi.food_id
                LEFT JOIN categories c ON c.category_id = f.category_id
                WHERE DATE(o.created_at) = %s AND {NOT_CANCELLED}
                GROUP BY category ORDER BY revenue DESC""",
            (day,),
        )

    @staticmethod
    def by_category_range(start, end):
        return fetch_all(
            f"""SELECT COALESCE(c.category_name, 'Other') AS category, SUM(oi.quantity) AS qty,
                       SUM(oi.line_total) AS revenue
                FROM order_items oi
                JOIN orders o ON o.order_id = oi.order_id
                LEFT JOIN food_items f ON f.food_id = oi.food_id
                LEFT JOIN categories c ON c.category_id = f.category_id
                WHERE DATE(o.created_at) BETWEEN %s AND %s AND {NOT_CANCELLED}
                GROUP BY category ORDER BY revenue DESC""",
            (start, end),
        )

    @staticmethod
    def by_payment(day):
        return fetch_all(
            f"""SELECT o.payment_method AS method, COUNT(*) AS orders, SUM(o.total) AS revenue
                FROM orders o WHERE DATE(o.created_at) = %s AND {NOT_CANCELLED}
                GROUP BY o.payment_method ORDER BY revenue DESC""",
            (day,),
        )

    @staticmethod
    def series(days=7, end=None):
        end = end or date.today()
        start = end - timedelta(days=days - 1)
        rows = fetch_all(
            f"""SELECT DATE(o.created_at) AS d, COUNT(*) AS orders, SUM(o.total) AS revenue
                FROM orders o WHERE DATE(o.created_at) BETWEEN %s AND %s AND {NOT_CANCELLED}
                GROUP BY d""",
            (start, end),
        )
        by_day = {r["d"]: r for r in rows}
        out = []
        for i in range(days):
            d = start + timedelta(days=i)
            r = by_day.get(d)
            out.append({"date": d, "label": d.strftime("%a %d"), "orders": int(r["orders"]) if r else 0,
                        "revenue": float(r["revenue"]) if r else 0.0})
        return out

    @staticmethod
    def orders_for_day(day):
        return fetch_all(
            """SELECT o.*, u.full_name, u.student_id,
                      (SELECT GROUP_CONCAT(CONCAT(oi.quantity, ' x ', oi.food_name) SEPARATOR ', ')
                       FROM order_items oi WHERE oi.order_id = o.order_id) AS summary
               FROM orders o JOIN users u ON u.user_id = o.user_id
               WHERE DATE(o.created_at) = %s ORDER BY o.created_at""",
            (day,),
        )

    @staticmethod
    def status_today(day):
        return fetch_all(
            "SELECT status, COUNT(*) AS n FROM orders WHERE DATE(created_at) = %s GROUP BY status", (day,)
        )
