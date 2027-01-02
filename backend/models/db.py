"""MySQL connection lifecycle and small query helpers."""

import threading
import time
import mysql.connector
from flask import current_app, g
from werkzeug.security import generate_password_hash

_schema_initialized = False
_thread_local = threading.local()
_cache = {}
_cache_lock = threading.RLock()


def cache_get(key):
    with _cache_lock:
        entry = _cache.get(key)
        if entry and entry[0] > time.monotonic():
            return entry[1]
        if key in _cache:
            del _cache[key]
        return None


def cache_set(key, value, ttl=60):
    with _cache_lock:
        _cache[key] = (time.monotonic() + ttl, value)
    return value


def cache_invalidate(prefix=""):
    with _cache_lock:
        if not prefix:
            _cache.clear()
            return
        for k in [k for k in _cache if k.startswith(prefix)]:
            del _cache[k]


def _ensure_schema(raw_connection):
    """Create missing tables and initial seed rows once per process (never overwrites existing data)."""
    global _schema_initialized
    if _schema_initialized:
        return
    cur = raw_connection.cursor()
    try:
        cur.execute("SHOW TABLES LIKE 'food_items'")
        if cur.fetchone():
            _schema_initialized = True
            return

        ddl_statements = [
            """CREATE TABLE IF NOT EXISTS users (
                user_id INT NOT NULL AUTO_INCREMENT,
                username VARCHAR(50) NOT NULL,
                email VARCHAR(100) NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                full_name VARCHAR(100) NOT NULL,
                role ENUM('admin','student') NOT NULL DEFAULT 'student',
                student_id VARCHAR(30) DEFAULT NULL,
                phone VARCHAR(20) DEFAULT NULL,
                department VARCHAR(80) DEFAULT NULL,
                is_active TINYINT(1) NOT NULL DEFAULT 1,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id),
                UNIQUE KEY username (username),
                UNIQUE KEY email (email)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS categories (
                category_id INT NOT NULL AUTO_INCREMENT,
                category_name VARCHAR(60) NOT NULL,
                description VARCHAR(255) DEFAULT NULL,
                icon VARCHAR(40) NOT NULL DEFAULT 'fa-utensils',
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (category_id),
                UNIQUE KEY category_name (category_name)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS food_items (
                food_id INT NOT NULL AUTO_INCREMENT,
                category_id INT NOT NULL,
                food_name VARCHAR(100) NOT NULL,
                description VARCHAR(255) DEFAULT NULL,
                price DECIMAL(8,2) NOT NULL,
                image VARCHAR(255) DEFAULT NULL,
                is_veg TINYINT(1) NOT NULL DEFAULT 1,
                is_available TINYINT(1) NOT NULL DEFAULT 1,
                is_featured TINYINT(1) NOT NULL DEFAULT 0,
                prep_time_min INT NOT NULL DEFAULT 10,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (food_id),
                KEY idx_food_category (category_id),
                KEY idx_food_name (food_name),
                CONSTRAINT fk_food_category FOREIGN KEY (category_id) REFERENCES categories (category_id) ON DELETE RESTRICT ON UPDATE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS cart_items (
                cart_id INT NOT NULL AUTO_INCREMENT,
                user_id INT NOT NULL,
                food_id INT NOT NULL,
                quantity INT NOT NULL DEFAULT 1,
                added_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (cart_id),
                UNIQUE KEY uq_cart_user_food (user_id, food_id),
                KEY fk_cart_food (food_id),
                CONSTRAINT fk_cart_food FOREIGN KEY (food_id) REFERENCES food_items (food_id) ON DELETE CASCADE,
                CONSTRAINT fk_cart_user FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS orders (
                order_id INT NOT NULL AUTO_INCREMENT,
                order_code VARCHAR(20) NOT NULL,
                token_no INT NOT NULL DEFAULT 1,
                user_id INT NOT NULL,
                subtotal DECIMAL(10,2) NOT NULL,
                tax DECIMAL(10,2) NOT NULL DEFAULT 0.00,
                total DECIMAL(10,2) NOT NULL,
                status ENUM('Pending','Preparing','Ready','Completed','Cancelled') NOT NULL DEFAULT 'Pending',
                payment_method ENUM('UPI','Card','Cash') NOT NULL DEFAULT 'Cash',
                payment_status ENUM('Pending','Paid','Refunded','Cancelled') NOT NULL DEFAULT 'Pending',
                pickup_slot VARCHAR(40) NOT NULL DEFAULT 'As soon as possible',
                notes VARCHAR(255) DEFAULT NULL,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                PRIMARY KEY (order_id),
                UNIQUE KEY order_code (order_code),
                KEY idx_order_user (user_id),
                KEY idx_order_status (status),
                KEY idx_order_created (created_at),
                CONSTRAINT fk_order_user FOREIGN KEY (user_id) REFERENCES users (user_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS order_items (
                order_item_id INT NOT NULL AUTO_INCREMENT,
                order_id INT NOT NULL,
                food_id INT DEFAULT NULL,
                food_name VARCHAR(100) NOT NULL,
                unit_price DECIMAL(8,2) NOT NULL,
                quantity INT NOT NULL,
                line_total DECIMAL(10,2) NOT NULL,
                PRIMARY KEY (order_item_id),
                KEY idx_oi_order (order_id),
                KEY idx_oi_food (food_id),
                CONSTRAINT fk_oi_food FOREIGN KEY (food_id) REFERENCES food_items (food_id) ON DELETE SET NULL,
                CONSTRAINT fk_oi_order FOREIGN KEY (order_id) REFERENCES orders (order_id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS payments (
                payment_id INT NOT NULL AUTO_INCREMENT,
                order_id INT NOT NULL,
                method ENUM('UPI','Card','Cash') NOT NULL,
                amount DECIMAL(10,2) NOT NULL,
                status ENUM('Success','Pending','Refunded','Cancelled') NOT NULL DEFAULT 'Pending',
                transaction_ref VARCHAR(40) DEFAULT NULL,
                detail VARCHAR(80) DEFAULT NULL,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (payment_id),
                KEY idx_pay_order (order_id),
                CONSTRAINT fk_pay_order FOREIGN KEY (order_id) REFERENCES orders (order_id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS order_status_log (
                log_id INT NOT NULL AUTO_INCREMENT,
                order_id INT NOT NULL,
                status ENUM('Pending','Preparing','Ready','Completed','Cancelled') NOT NULL,
                changed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (log_id),
                KEY idx_log_order (order_id),
                CONSTRAINT fk_log_order FOREIGN KEY (order_id) REFERENCES orders (order_id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS contact_messages (
                message_id INT NOT NULL AUTO_INCREMENT,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) NOT NULL,
                phone VARCHAR(20) DEFAULT NULL,
                subject VARCHAR(150) NOT NULL,
                message TEXT NOT NULL,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (message_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
        ]
        for stmt in ddl_statements:
            cur.execute(stmt)

        cur.executemany(
            "INSERT IGNORE INTO users (user_id, username, email, password_hash, full_name, role, student_id, phone, department) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            [
                (1, "admin", "admin@smartcanteen.local", generate_password_hash("Admin@123"), "Canteen Admin", "admin", None, "9876500000", "Administration"),
                (2, "student", "student@smartcanteen.local", generate_password_hash("Student@123"), "Demo Student", "student", "CS24001", "9876500001", "Computer Science"),
            ],
        )
        cur.executemany(
            "INSERT IGNORE INTO categories (category_id, category_name, description, icon) VALUES (%s,%s,%s,%s)",
            [
                (1, "Breakfast", "South Indian morning favourites, served until 11 AM.", "fa-sun"),
                (2, "Meals & Biryani", "Full meals, biryani and rice bowls for lunch.", "fa-bowl-rice"),
                (3, "Fast Food", "Burgers, noodles, fried rice and fries.", "fa-burger"),
                (4, "Snacks", "Quick bites for the break between classes.", "fa-cookie-bite"),
                (5, "Beverages", "Hot and cold drinks, from filter coffee to lassi.", "fa-mug-hot"),
                (6, "Desserts", "Something sweet to end the meal.", "fa-ice-cream"),
            ],
        )
        cur.executemany(
            "INSERT IGNORE INTO food_items (food_id, category_id, food_name, description, price, image, is_veg, is_available, is_featured, prep_time_min) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            [
                (1, 1, "Idli Sambar", "Three soft steamed idlis with hot sambar and coconut chutney.", 30.00, "images/food/idli-sambar.svg", 1, 1, 0, 5),
                (2, 1, "Masala Dosa", "Crisp golden dosa filled with spiced potato masala, served with chutneys and sambar.", 50.00, "images/food/masala-dosa.svg", 1, 1, 1, 10),
                (3, 1, "Ghee Pongal", "Creamy rice and moong dal cooked with pepper, cumin and a spoon of ghee.", 45.00, "images/food/ghee-pongal.svg", 1, 1, 0, 8),
                (4, 1, "Poori Masala", "Two puffed pooris with a warm potato masala.", 45.00, "images/food/poori-masala.svg", 1, 1, 0, 10),
                (5, 1, "Medu Vada", "Crunchy outside, fluffy inside. Served with sambar and chutney.", 25.00, "images/food/medu-vada.svg", 1, 1, 0, 6),
                (6, 2, "Veg Meals", "Rice, sambar, rasam, two poriyals, curd, pickle and papad.", 70.00, "images/food/veg-meals.svg", 1, 1, 1, 8),
                (7, 2, "Veg Biryani", "Fragrant basmati rice with vegetables, mint and raita.", 80.00, "images/food/veg-biryani.svg", 1, 1, 0, 12),
                (8, 2, "Chicken Biryani", "Dum-style biryani with tender chicken, boiled egg and raita.", 120.00, "images/food/chicken-biryani.svg", 0, 1, 1, 15),
                (9, 2, "Curd Rice", "Cool curd rice tempered with mustard, topped with pomegranate.", 40.00, "images/food/curd-rice.svg", 1, 1, 0, 4),
                (10, 2, "Lemon Rice", "Tangy lemon rice with peanuts and curry leaves.", 45.00, "images/food/lemon-rice.svg", 1, 1, 0, 6),
                (11, 3, "Veg Fried Rice", "Wok-tossed rice with carrot, beans, cabbage and spring onion.", 70.00, "images/food/veg-fried-rice.svg", 1, 1, 0, 10),
                (12, 3, "Veg Noodles", "Hakka noodles with crunchy vegetables in a light soy sauce.", 65.00, "images/food/veg-noodles.svg", 1, 1, 0, 10),
                (13, 3, "Chicken Noodles", "Spicy noodles tossed with chicken strips and vegetables.", 90.00, "images/food/chicken-noodles.svg", 0, 1, 0, 12),
                (14, 3, "Veg Burger", "Crispy veg patty, lettuce, tomato and cheese in a toasted bun.", 55.00, "images/food/veg-burger.svg", 1, 1, 1, 8),
                (15, 3, "Chicken Burger", "Juicy crumb-fried chicken patty with cheese and mayo.", 85.00, "images/food/chicken-burger.svg", 0, 1, 0, 10),
                (16, 3, "French Fries", "Hot, salted fries served with tomato ketchup.", 50.00, "images/food/french-fries.svg", 1, 1, 0, 6),
                (17, 4, "Samosa (2 pcs)", "Two crisp samosas stuffed with spiced potato and peas.", 20.00, "images/food/samosa.svg", 1, 1, 1, 3),
                (18, 4, "Veg Puff", "Flaky puff pastry with a spicy vegetable filling.", 20.00, "images/food/veg-puff.svg", 1, 1, 0, 3),
                (19, 4, "Egg Puff", "Flaky puff pastry wrapped around a masala egg.", 25.00, "images/food/egg-puff.svg", 0, 1, 0, 3),
                (20, 4, "Veg Sandwich", "Grilled sandwich with cucumber, tomato and green chutney.", 40.00, "images/food/veg-sandwich.svg", 1, 1, 0, 6),
                (21, 4, "Cheese Sandwich", "Toasted sandwich loaded with melted cheese and veggies.", 50.00, "images/food/cheese-sandwich.svg", 1, 1, 0, 7),
                (22, 5, "Filter Coffee", "Strong South Indian decoction coffee, served in a steel tumbler.", 15.00, "images/food/filter-coffee.svg", 1, 1, 1, 3),
                (23, 5, "Masala Tea", "Ginger and cardamom tea, brewed fresh.", 12.00, "images/food/masala-tea.svg", 1, 1, 0, 3),
                (24, 5, "Fresh Lime Soda", "Sweet or salted. Cold, fizzy and very refreshing.", 25.00, "images/food/fresh-lime-soda.svg", 1, 1, 0, 3),
                (25, 5, "Mango Lassi", "Thick chilled yoghurt drink blended with ripe mango.", 35.00, "images/food/mango-lassi.svg", 1, 1, 1, 4),
                (26, 5, "Cold Coffee", "Chilled coffee blended with milk and topped with cream.", 45.00, "images/food/cold-coffee.svg", 1, 1, 0, 5),
                (27, 6, "Gulab Jamun (2 pcs)", "Soft milk dumplings soaked in warm cardamom syrup.", 30.00, "images/food/gulab-jamun.svg", 1, 1, 0, 3),
                (28, 6, "Ice Cream Cup", "Three scoops of vanilla, strawberry and chocolate.", 35.00, "images/food/ice-cream-cup.svg", 1, 1, 0, 2),
                (29, 6, "Chocolate Brownie", "Fudgy chocolate brownie with a drizzle of cream.", 50.00, "images/food/chocolate-brownie.svg", 1, 1, 1, 3),
                (30, 6, "Semiya Payasam", "Warm vermicelli kheer with cashews and raisins.", 30.00, "images/food/semiya-payasam.svg", 1, 1, 0, 3),
                (31, 1, "Paneer Dosa", "Crisp dosa stuffed with spiced paneer cubes and onions, served with sambar and chutney.", 65.00, "images/food/paneer-dosa.svg", 1, 1, 1, 10),
                (32, 2, "Paneer Biryani", "Aromatic basmati rice layered with marinated paneer, mint and raita.", 100.00, "images/food/paneer-biryani.svg", 1, 1, 1, 12),
                (33, 3, "Margherita Pizza", "Stone-baked personal pizza with rich tomato sauce and melted mozzarella.", 95.00, "images/food/margherita-pizza.svg", 1, 1, 1, 12),
                (34, 4, "Paneer Roll", "Soft paratha wrap filled with grilled paneer tikka, onions and mint chutney.", 60.00, "images/food/paneer-roll.svg", 1, 1, 0, 7),
                (35, 5, "Watermelon Juice", "Freshly pressed chilled watermelon juice with a hint of mint.", 30.00, "images/food/watermelon-juice.svg", 1, 1, 0, 3),
                (36, 6, "Mango Ice Cream", "Two creamy scoops of Alphonso mango ice cream topped with nuts.", 40.00, "images/food/mango-ice-cream.svg", 1, 1, 0, 2),
            ],
        )
        raw_connection.commit()
        _schema_initialized = True
    except Exception:
        raw_connection.rollback()
        raise
    finally:
        cur.close()


class DictConnection:
    """Expose dictionary cursors by default to match the model layer."""

    def __init__(self, connection):
        self._connection = connection

    def cursor(self):
        return self._connection.cursor(dictionary=True)

    def __getattr__(self, name):
        return getattr(self._connection, name)


def _open_raw_connection():
    return mysql.connector.connect(
        host=current_app.config["MYSQL_HOST"],
        port=current_app.config["MYSQL_PORT"],
        user=current_app.config["MYSQL_USER"],
        password=current_app.config["MYSQL_PASSWORD"],
        database=current_app.config["MYSQL_DB"],
        connection_timeout=current_app.config["MYSQL_CONNECT_TIMEOUT"],
        charset=current_app.config["MYSQL_CHARSET"],
        autocommit=False,
    )


def get_connection():
    """Return this worker thread's persistent connection to smart_canteen."""
    connection = getattr(g, "_mysql_connection", None)
    if connection is not None and connection.is_connected():
        return connection

    raw_connection = getattr(_thread_local, "raw_conn", None)
    if raw_connection is not None:
        try:
            if not raw_connection.is_connected():
                raw_connection.ping(reconnect=True, attempts=1, delay=0)
        except Exception:
            try:
                raw_connection.close()
            except Exception:
                pass
            raw_connection = None

    if raw_connection is None:
        raw_connection = _open_raw_connection()
        _thread_local.raw_conn = raw_connection

    _ensure_schema(raw_connection)
    connection = DictConnection(raw_connection)
    g._mysql_connection = connection
    return connection


def close_connection(_error=None):
    """Reset any uncommitted transaction at request end while keeping the thread's socket open."""
    connection = g.pop("_mysql_connection", None)
    if connection is not None and _error is not None:
        try:
            connection.rollback()
        except Exception:
            pass


def get_db_info():
    """Return the configured database label for the admin database page."""
    return f"MySQL Server ({current_app.config['MYSQL_DB']})"


def fetch_all(sql, params=()):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(sql, params)
        return list(cursor.fetchall())
    finally:
        cursor.close()


def fetch_one(sql, params=()):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(sql, params)
        return cursor.fetchone()
    finally:
        cursor.close()


def scalar(sql, params=(), default=0):
    row = fetch_one(sql, params)
    if not row:
        return default
    value = next(iter(row.values()))
    return default if value is None else value


def execute(sql, params=()):
    """Run one write statement and commit. Returns its inserted id."""
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(sql, params)
        connection.commit()
        return cursor.lastrowid
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
