"""
tests/smoke_test.py
End-to-end check of the whole application against your real MySQL database.

    cd backend
    python ../tests/smoke_test.py

It registers a throw-away student, walks through ordering, payment, tracking and the
admin screens, then deletes everything it created. Exit code 0 = all good.
"""

import io
import os
import re
import sys
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))
os.chdir(os.path.join(ROOT, "backend"))

from app import app            # noqa: E402

app.config["TESTING"] = True
passed, failed = [], []


def check(name, condition, detail=""):
    (passed if condition else failed).append(name)
    print(("  PASS  " if condition else "  FAIL  ") + name + (f"   -> {detail}" if detail and not condition else ""))


def token(client):
    with client.session_transaction() as s:
        s.setdefault("_csrf", "test-token")
        return s["_csrf"]


def post(client, url, data=None, **kw):
    data = dict(data or {})
    data["csrf_token"] = token(client)
    return client.post(url, data=data, follow_redirects=kw.pop("follow", False), **kw)


def jpost(client, url, payload):
    return client.post(url, json=payload, headers={"X-CSRF-Token": token(client)})


def main():
    uid = uuid.uuid4().hex[:6]
    username, email = f"t_{uid}", f"t_{uid}@example.com"
    created_food = None
    student, admin = app.test_client(), app.test_client()

    with app.app_context():
        print("\n== Public pages")
        for url in ("/", "/login", "/register", "/contact", "/order", "/database", "/database?table=orders", "/database?table=schema_sql"):
            check(f"GET {url} is 200", student.get(url).status_code == 200)
        check("home page shows canteen content", b"Order lunch before the bell rings" in student.get("/").data)
        check("old project text is gone", b"StaffSync" not in student.get("/").data and b"Employee" not in student.get("/").data)
        check("protected pages redirect guests", student.get("/menu").status_code == 302 and student.get("/admin").status_code == 302)
        check("dashboard redirects", student.get("/dashboard").status_code == 302)
        check("404 page works", student.get("/does-not-exist").status_code == 404)

        r = post(student, "/contact", {"name": "Test Visitor", "email": "visitor@example.com", "phone": "9876543210", "subject": "General Inquiry", "message": "Delicious meals and fast service!"}, follow=True)
        check("contact message submission works", r.status_code == 200 and b"Your message has been received" in r.data)

        print("\n== Security basics")
        r = student.post("/login", data={"username": "admin", "password": "Admin@123"})
        check("POST without CSRF token is rejected", r.status_code in (302, 400) and b"Welcome" not in r.data)
        check("workspace API needs a token", student.get("/workspace/api/tree").status_code == 403)

        print("\n== Registration & login")
        r = post(student, "/register", {"full_name": "Test Student", "student_id": f"T{uid}", "username": username, "email": email,
                                       "password": "weak", "confirm_password": "weak"})
        check("weak password rejected", r.status_code == 400)
        r = post(student, "/register", {"full_name": "Test Student", "student_id": f"T{uid}", "username": username, "email": email,
                                       "password": "Secret123", "confirm_password": "Secret123", "phone": "9876543210"})
        check("registration redirects to login", r.status_code == 302 and "/login" in r.headers["Location"])
        r = post(student, "/register", {"full_name": "Dup", "student_id": "X1", "username": username, "email": "other@example.com",
                                       "password": "Secret123", "confirm_password": "Secret123"})
        check("duplicate username rejected", r.status_code == 400)
        r = post(student, "/login", {"username": username, "password": "wrongpass1"})
        check("wrong password rejected", r.status_code == 401)
        r = post(student, "/login", {"username": email, "password": "Secret123"})
        check("login with email works, goes to student dashboard", r.status_code == 302 and "/student/dashboard" in r.headers["Location"])
        check("student cannot open admin area", student.get("/admin").status_code == 302)

        print("\n== Student pages")
        for url in ("/student/dashboard", "/menu", "/menu?category=1", "/menu?diet=veg&sort=price_low", "/menu?q=dosa",
                    "/cart", "/orders", "/profile", "/change-password"):
            check(f"GET {url}", student.get(url).status_code == 200)
        check("search finds Masala Dosa", b"Masala Dosa" in student.get("/menu?q=dosa").data)
        check("non-veg filter hides veg-only dishes", b"Masala Dosa" not in student.get("/menu?diet=nonveg").data)

        print("\n== Cart")
        from models.food import FoodModel
        dosa = [f for f in FoodModel.get_all() if f["food_name"] == "Masala Dosa"][0]
        coffee = [f for f in FoodModel.get_all() if f["food_name"] == "Filter Coffee"][0]
        d = jpost(student, "/cart/add", {"food_id": dosa["food_id"], "quantity": 1}).get_json()
        check("add to cart", d["ok"] and d["cart_count"] == 1, d)
        d = jpost(student, "/cart/add", {"food_id": coffee["food_id"], "quantity": 2}).get_json()
        check("add second item", d["cart_count"] == 3)
        d = jpost(student, "/cart/update", {"food_id": coffee["food_id"], "quantity": 3}).get_json()
        check("update quantity recalculates", d["cart_count"] == 4 and d["line_total"] == 45.0, d)
        check("totals include 5% GST", abs(d["subtotal"] * 1.05 - d["total"]) < 0.01, d)
        check("cart add without CSRF header is rejected", student.post("/cart/add", json={"food_id": 1}).status_code == 400)
        check("unknown food id is 404", jpost(student, "/cart/add", {"food_id": 99999}).status_code == 404)
        check("cart page lists items", b"Masala Dosa" in student.get("/cart").data and b"Filter Coffee" in student.get("/cart").data)

        print("\n== Checkout & payment")
        check("checkout page renders", student.get("/checkout").status_code == 200)
        r = post(student, "/checkout", {"method": "UPI", "pickup_slot": "As soon as possible", "upi_id": "bad id"})
        check("invalid UPI rejected", r.status_code == 400)
        r = post(student, "/checkout", {"method": "Card", "pickup_slot": "As soon as possible", "card_number": "4242 4242 4242 4241",
                                       "card_name": "T S", "card_expiry": "12/40", "card_cvv": "123"})
        check("card failing Luhn rejected", r.status_code == 400)
        r = post(student, "/checkout", {"method": "Card", "pickup_slot": "As soon as possible", "card_number": "4000 0000 0000 0002",
                                       "card_name": "T S", "card_expiry": "12/40", "card_cvv": "123"})
        check("demo decline card is declined", r.status_code == 400 and b"declined" in r.data.lower())
        r = post(student, "/checkout", {"method": "Card", "pickup_slot": "As soon as possible", "card_number": "4242 4242 4242 4242",
                                       "card_name": "T S", "card_expiry": "12/40", "card_cvv": "123", "notes": "less spicy"})
        check("valid card places the order", r.status_code == 302 and "/confirmation" in r.headers["Location"], r.status_code)
        order_id = int(re.search(r"/orders/(\d+)/confirmation", r.headers["Location"]).group(1))
        check("cart is emptied after ordering", jpost(student, "/cart/add", {"food_id": dosa["food_id"]}).get_json()["cart_count"] == 1)
        jpost(student, "/cart/remove", {"food_id": dosa["food_id"]})
        c = student.get(f"/orders/{order_id}/confirmation")
        check("confirmation page shows token slip", c.status_code == 200 and b"Show this number at the counter" in c.data)
        check("card number is never stored", b"4242 4242 4242 4242" not in c.data and b"Card ending 4242" in c.data)

        # Customer Order Page direct order placement
        r_co = post(student, "/order", {f"qty_{dosa['food_id']}": "1", "method": "Cash", "pickup_slot": "As soon as possible", "notes": "Customer order test"}, follow=True)
        check("place order via customer order page works", r_co.status_code == 200 and b"Show this number at the counter" in r_co.data)

        print("\n== Tracking & history")
        j = student.get(f"/orders/{order_id}/status.json").get_json()
        check("status JSON is Pending/Paid", j["status"] == "Pending" and j["payment_status"] == "Paid", j)
        check("track page renders", student.get(f"/orders/{order_id}/track").status_code == 200)
        check("track shortcut opens the active order", f"/orders/{order_id}/track" in student.get("/track").headers["Location"])
        check("history lists the order", f"SC{10000 + order_id}".encode() in student.get("/orders").data)
        check("history filter by status", b"SC" in student.get("/orders?status=Pending").data)
        check("detail page renders", student.get(f"/orders/{order_id}").status_code == 200)
        check("another student's order is hidden (404)", student.get("/orders/1/track").status_code == 404)

        print("\n== Admin")
        r = post(admin, "/login", {"username": "admin", "password": "Admin@123"})
        check("admin login goes to admin dashboard", r.status_code == 302 and "/admin" in r.headers["Location"])
        for url in ("/admin", "/admin/dashboard", "/admin/messages", "/admin/orders", "/admin/orders?status=All", "/admin/foods", "/admin/foods/add", "/admin/categories",
                    "/admin/reports/daily", f"/admin/orders/{order_id}", "/admin/foods?availability=soldout"):
            check(f"GET {url}", admin.get(url).status_code == 200)
        check("admin does not see student pages", admin.get("/menu").status_code == 302)

        print("\n== Admin: order flow")
        for step, expect in (("Preparing", b"preparing"), ("Ready", b"ready"), ("Completed", b"completed")):
            r = post(admin, f"/admin/orders/{order_id}/status", {"action": "next"})
            j = student.get(f"/orders/{order_id}/status.json").get_json()
            check(f"admin advances order to {step}", j["status"] == step, j)
        check("order cannot be advanced past Completed", post(admin, f"/admin/orders/{order_id}/status", {"action": "next"}).status_code == 302
              and student.get(f"/orders/{order_id}/status.json").get_json()["status"] == "Completed")

        # cash order: cancel by student, then another cash order completed by admin
        jpost(student, "/cart/add", {"food_id": coffee["food_id"], "quantity": 2})
        r = post(student, "/checkout", {"method": "Cash", "pickup_slot": "As soon as possible"})
        cash_id = int(re.search(r"/orders/(\d+)/", r.headers["Location"]).group(1))
        check("cash order starts unpaid", student.get(f"/orders/{cash_id}/status.json").get_json()["payment_status"] == "Pending")
        post(student, f"/orders/{cash_id}/cancel")
        j = student.get(f"/orders/{cash_id}/status.json").get_json()
        check("student can cancel a pending order", j["status"] == "Cancelled", j)

        jpost(student, "/cart/add", {"food_id": coffee["food_id"], "quantity": 1})
        r = post(student, "/checkout", {"method": "Cash", "pickup_slot": "As soon as possible"})
        cash2 = int(re.search(r"/orders/(\d+)/", r.headers["Location"]).group(1))
        post(admin, f"/admin/orders/{cash2}/status", {"action": "next"})
        post(student, f"/orders/{cash2}/cancel")
        check("student cannot cancel once cooking started", student.get(f"/orders/{cash2}/status.json").get_json()["status"] == "Preparing")
        post(admin, f"/admin/orders/{cash2}/paid")
        check("admin marks cash as paid", student.get(f"/orders/{cash2}/status.json").get_json()["payment_status"] == "Paid")
        post(admin, f"/admin/orders/{cash2}/status", {"action": "cancel"})
        check("admin cancel refunds a paid order", student.get(f"/orders/{cash2}/status.json").get_json()["payment_status"] == "Refunded")

        r = post(student, f"/orders/{order_id}/reorder")
        check("reorder puts items back in the cart", r.status_code == 302 and "/cart" in r.headers["Location"])
        post(student, "/cart/clear")

        print("\n== Admin: food & categories")
        from models.category import CategoryModel
        r = post(admin, "/admin/categories", {"category_name": f"Test Cat {uid}", "description": "tmp", "icon": "fa-utensils"})
        cat = CategoryModel.get_by_name(f"Test Cat {uid}")
        check("category created", cat is not None)
        post(admin, f"/admin/categories/{cat['category_id']}/edit", {"category_name": f"Test Cat {uid} X", "description": "d", "icon": "fa-fish"})
        check("category edited", CategoryModel.get_by_id(cat["category_id"])["category_name"].endswith("X"))
        png = io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"0" * 40)
        r = post(admin, "/admin/foods/add", {"food_name": f"Test Dish {uid}", "category_id": cat["category_id"], "description": "tmp", "price": "42.50",
                                            "prep_time_min": "7", "is_veg": "1", "is_available": "1", "image": (png, "dish.png")},
                 content_type="multipart/form-data")
        check("food added with image upload", r.status_code == 302, r.status_code)
        created_food = [f for f in FoodModel.get_all() if f["food_name"] == f"Test Dish {uid}"]
        check("food saved in DB with uploaded image path", bool(created_food) and created_food[0]["image"].startswith("uploads/"))
        fid = created_food[0]["food_id"]
        r = post(admin, "/admin/foods/add", {"food_name": "", "category_id": cat["category_id"], "price": "-5"})
        check("invalid food rejected", r.status_code == 200)
        r = post(admin, "/admin/foods/add", {"food_name": "Evil", "category_id": cat["category_id"], "price": "5", "image": (io.BytesIO(b"<svg onload=1>"), "x.svg")},
                 content_type="multipart/form-data")
        check("svg upload rejected", r.status_code == 200 and FoodModel.get_all(search="Evil") == [])
        post(admin, f"/admin/foods/{fid}/edit", {"food_name": f"Test Dish {uid}", "category_id": cat["category_id"], "price": "55", "prep_time_min": "5", "is_veg": "0", "is_available": "1"})
        check("food edited (price, non-veg)", float(FoodModel.get_by_id(fid)["price"]) == 55.0 and FoodModel.get_by_id(fid)["is_veg"] == 0)
        post(admin, f"/admin/foods/{fid}/toggle")
        check("sold-out toggle", FoodModel.get_by_id(fid)["is_available"] == 0)
        check("sold-out item cannot be added to cart", jpost(student, "/cart/add", {"food_id": fid}).status_code == 409)
        post(admin, f"/admin/categories/{cat['category_id']}/delete")
        check("category with items cannot be deleted", CategoryModel.get_by_id(cat["category_id"]) is not None)
        post(admin, f"/admin/foods/{fid}/delete")
        check("food deleted", FoodModel.get_by_id(fid) is None)
        post(admin, f"/admin/categories/{cat['category_id']}/delete")
        check("empty category deleted", CategoryModel.get_by_id(cat["category_id"]) is None)

        print("\n== Reports")
        from datetime import date
        rep = admin.get(f"/admin/reports/daily?date={date.today().isoformat()}")
        check("daily report renders with data", rep.status_code == 200 and b"Total sales" in rep.data)
        check("report for old date renders", admin.get("/admin/reports/daily?date=2020-01-01").status_code == 200)
        check("report for garbage date falls back", admin.get("/admin/reports/daily?date=abc").status_code == 200)
        csv = admin.get("/admin/reports/daily/export")
        check("CSV export downloads", csv.status_code == 200 and csv.mimetype == "text/csv" and b"Daily Sales Report" in csv.data)

        print("\n== Profile")
        r = post(student, "/profile", {"full_name": "Test Student 2", "email": email, "phone": "9876543210", "department": "CS"})
        check("profile update", r.status_code == 302)
        r = post(student, "/change-password", {"current_password": "Secret123", "new_password": "Newpass456", "confirm_password": "Newpass456"})
        check("password change", r.status_code == 302 and "/profile" in r.headers["Location"])
        check("logout", student.get("/logout").status_code == 302 and student.get("/menu").status_code == 302)

        print("\n== Cleanup")
        from models.db import get_connection
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM orders WHERE user_id IN (SELECT user_id FROM users WHERE username=%s)", (username,))
        cur.execute("DELETE FROM users WHERE username=%s", (username,))
        conn.commit()
        cur.close()
        for f in os.listdir(app.config["UPLOAD_FOLDER"]):
            if f.endswith("dish.png"):
                os.remove(os.path.join(app.config["UPLOAD_FOLDER"], f))
        print("  removed test data")

    print(f"\n{len(passed)} passed, {len(failed)} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
