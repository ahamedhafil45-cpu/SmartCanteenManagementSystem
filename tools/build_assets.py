"""
tools/build_assets.py
Regenerates the generated assets of the project:
  * frontend/static/images/food/*.svg   (menu illustrations)
  * frontend/static/images/*.svg        (logo, hero art)
  * database.sql                        (new-install schema + demo data)

Run from the project root:
    python tools/build_assets.py
(needs Werkzeug, which is already part of backend/requirements.txt)
"""

import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from food_art import render  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402

TAX_RATE = 0.05

CATEGORIES = [
    # name, icon, description
    ("Breakfast", "fa-sun", "South Indian morning favourites, served until 11 AM."),
    ("Meals & Biryani", "fa-bowl-rice", "Full meals, biryani and rice bowls for lunch."),
    ("Fast Food", "fa-burger", "Burgers, noodles, fried rice and fries."),
    ("Snacks", "fa-cookie-bite", "Quick bites for the break between classes."),
    ("Beverages", "fa-mug-hot", "Hot and cold drinks, from filter coffee to lassi."),
    ("Desserts", "fa-ice-cream", "Something sweet to end the meal."),
]

# slug, category, name, description, price, veg, featured, prep_min, art kind, bg gradient, art colours
FOODS = [
    ("idli-sambar", 1, "Idli Sambar", "Three soft steamed idlis with hot sambar and coconut chutney.", 30, 1, 0, 5, "idli", ("#FFF1CF", "#FFD38A"), {}),
    ("masala-dosa", 1, "Masala Dosa", "Crisp golden dosa filled with spiced potato masala, served with chutneys and sambar.", 50, 1, 1, 10, "dosa", ("#FFE9C2", "#FFC36B"), {"main": "#E2A24A"}),
    ("ghee-pongal", 1, "Ghee Pongal", "Creamy rice and moong dal cooked with pepper, cumin and a spoon of ghee.", 45, 1, 0, 8, "pongal", ("#FFF4D1", "#F8D77D"), {}),
    ("poori-masala", 1, "Poori Masala", "Two puffed pooris with a warm potato masala.", 45, 1, 0, 10, "poori", ("#FFEBC9", "#F7BE6A"), {}),
    ("medu-vada", 1, "Medu Vada", "Crunchy outside, fluffy inside. Served with sambar and chutney.", 25, 1, 0, 6, "vada", ("#FDEBD0", "#F3B979"), {}),

    ("veg-meals", 2, "Veg Meals", "Rice, sambar, rasam, two poriyals, curd, pickle and papad.", 70, 1, 1, 8, "meals", ("#E6F4EA", "#A9D8B8"), {}),
    ("veg-biryani", 2, "Veg Biryani", "Fragrant basmati rice with vegetables, mint and raita.", 80, 1, 0, 12, "biryani", ("#FFF0D2", "#F6C26B"), {"main": "#E9A63B"}),
    ("chicken-biryani", 2, "Chicken Biryani", "Dum-style biryani with tender chicken, boiled egg and raita.", 120, 0, 1, 15, "biryani", ("#FFE2C6", "#F2A65A"), {"main": "#D9822B", "nonveg": True}),
    ("curd-rice", 2, "Curd Rice", "Cool curd rice tempered with mustard, topped with pomegranate.", 40, 1, 0, 4, "curdrice", ("#EAF4FB", "#BBD9EE"), {}),
    ("lemon-rice", 2, "Lemon Rice", "Tangy lemon rice with peanuts and curry leaves.", 45, 1, 0, 6, "friedrice", ("#FFF8CC", "#F5E27A"), {"main": "#F2D544"}),

    ("veg-fried-rice", 3, "Veg Fried Rice", "Wok-tossed rice with carrot, beans, cabbage and spring onion.", 70, 1, 0, 10, "friedrice", ("#FFF0D6", "#F8C987"), {"main": "#E7B24F"}),
    ("veg-noodles", 3, "Veg Noodles", "Hakka noodles with crunchy vegetables in a light soy sauce.", 65, 1, 0, 10, "noodles", ("#FFE7DA", "#F7B38F"), {"main": "#D9A441"}),
    ("chicken-noodles", 3, "Chicken Noodles", "Spicy noodles tossed with chicken strips and vegetables.", 90, 0, 0, 12, "noodles", ("#FFE0D1", "#F29E78"), {"main": "#C98A2F"}),
    ("veg-burger", 3, "Veg Burger", "Crispy veg patty, lettuce, tomato and cheese in a toasted bun.", 55, 1, 1, 8, "burger", ("#FFEAC8", "#FAC27A"), {}),
    ("chicken-burger", 3, "Chicken Burger", "Juicy crumb-fried chicken patty with cheese and mayo.", 85, 0, 0, 10, "burger", ("#FFE0C2", "#F4A460"), {"chicken": True}),
    ("french-fries", 3, "French Fries", "Hot, salted fries served with tomato ketchup.", 50, 1, 0, 6, "fries", ("#FFE3E0", "#F7A9A2"), {}),

    ("samosa", 4, "Samosa (2 pcs)", "Two crisp samosas stuffed with spiced potato and peas.", 20, 1, 1, 3, "samosa", ("#FFF0D8", "#F6C98C"), {}),
    ("veg-puff", 4, "Veg Puff", "Flaky puff pastry with a spicy vegetable filling.", 20, 1, 0, 3, "puff", ("#FFEFCF", "#F2C47C"), {}),
    ("egg-puff", 4, "Egg Puff", "Flaky puff pastry wrapped around a masala egg.", 25, 0, 0, 3, "puff", ("#FFE9D2", "#EDB77E"), {"egg": True}),
    ("veg-sandwich", 4, "Veg Sandwich", "Grilled sandwich with cucumber, tomato and green chutney.", 40, 1, 0, 6, "sandwich", ("#E9F5DD", "#BCDD98"), {"main": "#FBC02D"}),
    ("cheese-sandwich", 4, "Cheese Sandwich", "Toasted sandwich loaded with melted cheese and veggies.", 50, 1, 0, 7, "sandwich", ("#FFF3D0", "#F6D77E"), {"main": "#FFB300"}),

    ("filter-coffee", 5, "Filter Coffee", "Strong South Indian decoction coffee, served in a steel tumbler.", 15, 1, 1, 3, "coffee", ("#F3E5D8", "#D9B79A"), {"main": "#8A5A33"}),
    ("masala-tea", 5, "Masala Tea", "Ginger and cardamom tea, brewed fresh.", 12, 1, 0, 3, "tea", ("#FDEBD6", "#F1BE85"), {"main": "#D58B3E"}),
    ("fresh-lime-soda", 5, "Fresh Lime Soda", "Sweet or salted. Cold, fizzy and very refreshing.", 25, 1, 0, 3, "glass", ("#E5F6D4", "#B7E08A"), {"main": "#D5EE9B", "lime": True}),
    ("mango-lassi", 5, "Mango Lassi", "Thick chilled yoghurt drink blended with ripe mango.", 35, 1, 1, 4, "glass", ("#FFF1C2", "#FFD361"), {"main": "#FFC93C", "straw": "#E53935", "mango": True}),
    ("cold-coffee", 5, "Cold Coffee", "Chilled coffee blended with milk and topped with cream.", 45, 1, 0, 5, "glass", ("#EFE2D6", "#CDA98B"), {"main": "#A9714B", "top": "#F5E6D3", "cream": True, "straw": "#5D4037"}),

    ("gulab-jamun", 6, "Gulab Jamun (2 pcs)", "Soft milk dumplings soaked in warm cardamom syrup.", 30, 1, 0, 3, "gulab", ("#FFE6D5", "#F3AE84"), {}),
    ("ice-cream-cup", 6, "Ice Cream Cup", "Three scoops of vanilla, strawberry and chocolate.", 35, 1, 0, 2, "icecream", ("#FFE4EC", "#F7B2C8"), {}),
    ("chocolate-brownie", 6, "Chocolate Brownie", "Fudgy chocolate brownie with a drizzle of cream.", 50, 1, 1, 3, "brownie", ("#F2E1D6", "#CFA58C"), {}),
    ("semiya-payasam", 6, "Semiya Payasam", "Warm vermicelli kheer with cashews and raisins.", 30, 1, 0, 3, "payasam", ("#FFF4CF", "#F5D77F"), {}),
]

STUDENTS = [
    ("student", "student@smartcanteen.local", "Demo Student", "CS24001", "9876500001", "Computer Science"),
    ("karthik", "karthik@smartcanteen.local", "Karthik R", "CS24012", "9876500002", "Computer Science"),
    ("meena", "meena@smartcanteen.local", "Meena S", "EC24007", "9876500003", "Electronics"),
    ("arjun", "arjun@smartcanteen.local", "Arjun K", "ME24021", "9876500004", "Mechanical"),
    ("divya", "divya@smartcanteen.local", "Divya P", "IT24015", "9876500005", "Information Technology"),
    ("irfan", "irfan@smartcanteen.local", "Mohamed Irfan", "CS24033", "9876500006", "Computer Science"),
    ("sneha", "sneha@smartcanteen.local", "Sneha L", "BC24004", "9876500007", "Commerce"),
    ("vignesh", "vignesh@smartcanteen.local", "Vignesh T", "EC24019", "9876500008", "Electronics"),
]

ADMIN_PASSWORD = "Admin@123"
STUDENT_PASSWORD = "Student@123"

SCHEMA = """\
-- =====================================================================
--  Smart Canteen Management System  -  MySQL schema + demo data
--  For a new, empty database only. Do not execute against an existing database.
--  backend/init_db.py only checks the existing schema.
--  Demo logins:  admin / Admin@123     student / Student@123
-- =====================================================================
CREATE DATABASE IF NOT EXISTS smart_canteen
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE smart_canteen;

CREATE TABLE users (
    user_id       INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    email         VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name     VARCHAR(100) NOT NULL,
    role          ENUM('admin','student') NOT NULL DEFAULT 'student',
    student_id    VARCHAR(30)  NULL,
    phone         VARCHAR(20)  NULL,
    department    VARCHAR(80)  NULL,
    is_active     TINYINT(1)   NOT NULL DEFAULT 1,
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE categories (
    category_id   INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(60)  NOT NULL UNIQUE,
    description   VARCHAR(255) NULL,
    icon          VARCHAR(40)  NOT NULL DEFAULT 'fa-utensils',
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE food_items (
    food_id       INT AUTO_INCREMENT PRIMARY KEY,
    category_id   INT          NOT NULL,
    food_name     VARCHAR(100) NOT NULL,
    description   VARCHAR(255) NULL,
    price         DECIMAL(8,2) NOT NULL,
    image         VARCHAR(255) NULL,
    is_veg        TINYINT(1)   NOT NULL DEFAULT 1,
    is_available  TINYINT(1)   NOT NULL DEFAULT 1,
    is_featured   TINYINT(1)   NOT NULL DEFAULT 0,
    prep_time_min INT          NOT NULL DEFAULT 10,
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_food_category FOREIGN KEY (category_id)
        REFERENCES categories(category_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    INDEX idx_food_category (category_id)
) ENGINE=InnoDB;

CREATE TABLE cart_items (
    cart_id   INT AUTO_INCREMENT PRIMARY KEY,
    user_id   INT NOT NULL,
    food_id   INT NOT NULL,
    quantity  INT NOT NULL DEFAULT 1,
    added_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_cart_user_food (user_id, food_id),
    CONSTRAINT fk_cart_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_cart_food FOREIGN KEY (food_id) REFERENCES food_items(food_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE orders (
    order_id       INT AUTO_INCREMENT PRIMARY KEY,
    order_code     VARCHAR(20)  NOT NULL UNIQUE,
    token_no       INT          NOT NULL DEFAULT 1,
    user_id        INT          NOT NULL,
    subtotal       DECIMAL(10,2) NOT NULL,
    tax            DECIMAL(10,2) NOT NULL DEFAULT 0,
    total          DECIMAL(10,2) NOT NULL,
    status         ENUM('Pending','Preparing','Ready','Completed','Cancelled') NOT NULL DEFAULT 'Pending',
    payment_method ENUM('UPI','Card','Cash') NOT NULL DEFAULT 'Cash',
    payment_status ENUM('Pending','Paid','Refunded','Cancelled') NOT NULL DEFAULT 'Pending',
    pickup_slot    VARCHAR(40)  NOT NULL DEFAULT 'As soon as possible',
    notes          VARCHAR(255) NULL,
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_order_user FOREIGN KEY (user_id) REFERENCES users(user_id),
    INDEX idx_order_user (user_id),
    INDEX idx_order_status (status),
    INDEX idx_order_created (created_at)
) ENGINE=InnoDB;

CREATE TABLE order_items (
    order_item_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id      INT NOT NULL,
    food_id       INT NULL,
    food_name     VARCHAR(100) NOT NULL,
    unit_price    DECIMAL(8,2) NOT NULL,
    quantity      INT NOT NULL,
    line_total    DECIMAL(10,2) NOT NULL,
    CONSTRAINT fk_oi_order FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
    CONSTRAINT fk_oi_food  FOREIGN KEY (food_id)  REFERENCES food_items(food_id) ON DELETE SET NULL,
    INDEX idx_oi_order (order_id)
) ENGINE=InnoDB;

CREATE TABLE payments (
    payment_id      INT AUTO_INCREMENT PRIMARY KEY,
    order_id        INT NOT NULL,
    method          ENUM('UPI','Card','Cash') NOT NULL,
    amount          DECIMAL(10,2) NOT NULL,
    status          ENUM('Success','Pending','Refunded','Cancelled') NOT NULL DEFAULT 'Pending',
    transaction_ref VARCHAR(40) NULL,
    detail          VARCHAR(80) NULL,
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_pay_order FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
    INDEX idx_pay_order (order_id)
) ENGINE=InnoDB;

CREATE TABLE order_status_log (
    log_id     INT AUTO_INCREMENT PRIMARY KEY,
    order_id   INT NOT NULL,
    status     ENUM('Pending','Preparing','Ready','Completed','Cancelled') NOT NULL,
    changed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_log_order FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
    INDEX idx_log_order (order_id)
) ENGINE=InnoDB;
"""


def q(value):
    """SQL string literal."""
    if value is None:
        return "NULL"
    return "'" + str(value).replace("\\", "\\\\").replace("'", "''") + "'"


def build_food_images():
    out_dir = os.path.join(ROOT, "frontend", "static", "images", "food")
    os.makedirs(out_dir, exist_ok=True)
    for i, (slug, _cat, _name, _d, _p, _v, _f, _t, kind, bg, colors) in enumerate(FOODS):
        svg = render(kind, bg, colors, f"{i}")
        with open(os.path.join(out_dir, f"{slug}.svg"), "w", encoding="utf-8") as fh:
            fh.write(svg)
    with open(os.path.join(out_dir, "placeholder.svg"), "w", encoding="utf-8") as fh:
        fh.write(render("placeholder", ("#EEF2F0", "#CFDAD5"), {}, "ph"))
    print(f"  wrote {len(FOODS) + 1} food illustrations")


def ts_expr(day_offset, hh, mm, ss=0):
    """Timestamp expression relative to the day the SQL is imported."""
    return f"TIMESTAMP(DATE_SUB(CURDATE(), INTERVAL {day_offset} DAY), '{hh:02d}:{mm:02d}:{ss:02d}')"


def build_sql():
    rng = random.Random(2026)
    lines = [SCHEMA]

    # ---- users
    admin_hash = generate_password_hash(ADMIN_PASSWORD)
    student_hash = generate_password_hash(STUDENT_PASSWORD)
    lines.append("-- ---------------------------------------------------------------- users")
    lines.append("INSERT INTO users (user_id, username, email, password_hash, full_name, role, student_id, phone, department) VALUES")
    rows = [f"(1, 'admin', 'admin@smartcanteen.local', {q(admin_hash)}, 'Canteen Admin', 'admin', NULL, '9876500000', 'Canteen Office')"]
    for i, (u, e, n, sid, ph, dept) in enumerate(STUDENTS, start=2):
        rows.append(f"({i}, {q(u)}, {q(e)}, {q(student_hash)}, {q(n)}, 'student', {q(sid)}, {q(ph)}, {q(dept)})")
    lines.append(",\n".join(rows) + ";\n")

    # ---- categories
    lines.append("-- ------------------------------------------------------------ categories")
    lines.append("INSERT INTO categories (category_id, category_name, description, icon) VALUES")
    lines.append(",\n".join(f"({i}, {q(n)}, {q(d)}, {q(ic)})" for i, (n, ic, d) in enumerate(CATEGORIES, start=1)) + ";\n")

    # ---- foods
    lines.append("-- ----------------------------------------------------------- food_items")
    lines.append("INSERT INTO food_items (food_id, category_id, food_name, description, price, image, is_veg, is_featured, prep_time_min) VALUES")
    rows = []
    for i, (slug, cat, name, desc, price, veg, feat, prep, *_rest) in enumerate(FOODS, start=1):
        rows.append(f"({i}, {cat}, {q(name)}, {q(desc)}, {price:.2f}, {q('images/food/' + slug + '.svg')}, {veg}, {feat}, {prep})")
    lines.append(",\n".join(rows) + ";\n")

    # ---- order history (last 14 days, relative to import day)
    foods = {i: f for i, f in enumerate(FOODS, start=1)}
    popular = {  # relative popularity weights
        "samosa": 9, "filter-coffee": 10, "masala-tea": 8, "masala-dosa": 8, "veg-biryani": 6, "chicken-biryani": 7,
        "veg-meals": 7, "veg-burger": 5, "french-fries": 5, "mango-lassi": 5, "idli-sambar": 6, "veg-puff": 5,
        "cold-coffee": 4, "chocolate-brownie": 3, "fresh-lime-soda": 4, "veg-fried-rice": 4, "veg-noodles": 4,
    }
    weights = [popular.get(foods[i][0], 2) for i in sorted(foods)]
    ids = sorted(foods)

    def pick_hour(day_idx):
        r = rng.random()
        if r < .32:
            return rng.randint(8, 10)      # breakfast rush
        if r < .78:
            return rng.randint(12, 13)     # lunch rush
        if r < .94:
            return rng.randint(15, 16)     # snack time
        return rng.choice([11, 14, 17])

    orders_sql, items_sql, pay_sql, log_sql = [], [], [], []
    order_id = 0
    for day in range(13, -1, -1):
        base = 14 + (3 if day % 7 in (1, 2) else 0) + rng.randint(-2, 5)
        if day == 0:
            base = 9
        day_orders = []
        for _ in range(base):
            hh = pick_hour(day)
            day_orders.append([hh * 60 + rng.randint(0, 59), None])
        day_orders.sort()
        if day == 0:
            # the three newest orders are still in the kitchen queue
            for slot, ago in zip(day_orders[-3:], (19, 11, 4)):
                slot[1] = ago
        for seq, (when, ago) in enumerate(day_orders, start=1):
            order_id += 1
            user_id = rng.randint(2, 1 + len(STUDENTS))
            n_lines = rng.choices([1, 2, 3, 4], [30, 40, 22, 8])[0]
            chosen = []
            while len(chosen) < n_lines:
                fid = rng.choices(ids, weights)[0]
                if fid not in chosen:
                    chosen.append(fid)
            subtotal = 0
            lines_for_order = []
            for fid in chosen:
                f = foods[fid]
                qty = rng.choices([1, 2, 3], [70, 24, 6])[0] if f[4] > 40 else rng.choices([1, 2, 3], [50, 36, 14])[0]
                total_line = f[4] * qty
                subtotal += total_line
                lines_for_order.append((fid, f[2], f[4], qty, total_line))
            tax = round(subtotal * TAX_RATE, 2)
            total = round(subtotal + tax, 2)

            if day == 0 and ago:
                created = f"GREATEST(TIMESTAMP(CURDATE(), '08:00:00'), NOW() - INTERVAL {ago} MINUTE)"
                status = "Pending" if ago < 7 else ("Preparing" if ago < 15 else "Ready")
            elif day == 0:
                # earlier orders of today: planned time, but never in the future
                created = f"LEAST(NOW() - INTERVAL 30 MINUTE, {ts_expr(0, when // 60, when % 60, rng.randint(0, 59))})"
                status = "Cancelled" if rng.random() < .035 else "Completed"
            else:
                created = ts_expr(day, when // 60, when % 60, rng.randint(0, 59))
                status = "Cancelled" if rng.random() < .035 else "Completed"

            method = rng.choices(["UPI", "Card", "Cash"], [52, 18, 30])[0]
            if method == "Cash":
                pay_status = "Paid" if status == "Completed" else ("Cancelled" if status == "Cancelled" else "Pending")
            else:
                pay_status = "Refunded" if status == "Cancelled" else "Paid"
            slot = rng.choice(["As soon as possible", "As soon as possible", "As soon as possible", "12:30 PM", "1:00 PM", "10:30 AM", "3:30 PM"])
            note = rng.choice([None, None, None, None, "Less spicy please", "No onion", "Extra chutney", "Pack separately"])
            code = f"SC{10000 + order_id}"
            orders_sql.append(
                f"({order_id}, {q(code)}, {seq}, {user_id}, {subtotal:.2f}, {tax:.2f}, {total:.2f}, {q(status)}, {q(method)}, {q(pay_status)}, {q(slot)}, {q(note)}, {created}, {created})"
            )
            for fid, fname, price, qty, lt in lines_for_order:
                items_sql.append(f"({order_id}, {fid}, {q(fname)}, {price:.2f}, {qty}, {lt:.2f})")

            # payments ledger
            if method == "Cash":
                p_status = {"Paid": "Success", "Pending": "Pending", "Cancelled": "Cancelled"}[pay_status]
                ref = f"CASH{order_id:06d}" if p_status == "Success" else None
                detail = "Cash at counter"
            else:
                p_status = "Refunded" if pay_status == "Refunded" else "Success"
                ref = f"TXN{rng.randint(10**9, 10**10 - 1)}"
                detail = f"UPI ID: {STUDENTS[user_id - 2][0]}@upi" if method == "UPI" else f"Card ending {rng.randint(1000, 9999)}"
            pay_sql.append(f"({order_id}, {q(method)}, {total:.2f}, {q(p_status)}, {q(ref)}, {q(detail)}, {created})")

            # status timeline
            log_sql.append(f"({order_id}, 'Pending', {created})")
            if status == "Cancelled":
                log_sql.append(f"({order_id}, 'Cancelled', ({created}) + INTERVAL 3 MINUTE)")
            else:
                steps = [("Preparing", rng.randint(1, 3)), ("Ready", rng.randint(8, 12)), ("Completed", rng.randint(13, 18))]
                reached = {"Pending": 0, "Preparing": 1, "Ready": 2, "Completed": 3}[status]
                for name, mins in steps[:reached]:
                    log_sql.append(f"({order_id}, {q(name)}, ({created}) + INTERVAL {mins} MINUTE)")

    lines.append("-- ---------------------------------------------------------------- orders")
    lines.append("INSERT INTO orders (order_id, order_code, token_no, user_id, subtotal, tax, total, status, payment_method, payment_status, pickup_slot, notes, created_at, updated_at) VALUES")
    lines.append(",\n".join(orders_sql) + ";\n")
    lines.append("INSERT INTO order_items (order_id, food_id, food_name, unit_price, quantity, line_total) VALUES")
    lines.append(",\n".join(items_sql) + ";\n")
    lines.append("INSERT INTO payments (order_id, method, amount, status, transaction_ref, detail, created_at) VALUES")
    lines.append(",\n".join(pay_sql) + ";\n")
    lines.append("INSERT INTO order_status_log (order_id, status, changed_at) VALUES")
    lines.append(",\n".join(log_sql) + ";\n")
    lines.append("-- Demo data ends here. Create your own account from the Register page.\n")

    with open(os.path.join(ROOT, "database.sql"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
    print(f"  wrote database.sql ({order_id} demo orders, {len(items_sql)} order lines)")


if __name__ == "__main__":
    print("Building assets...")
    build_food_images()
    build_sql()
