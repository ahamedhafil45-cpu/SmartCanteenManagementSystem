"""Read-only connection and schema check for the existing MySQL database.

    python init_db.py --check

This command never creates, alters, seeds, or deletes database objects or data.
"""

import sys

import mysql.connector

from config import Config


REQUIRED_COLUMNS = {
    "users": {
        "user_id", "username", "email", "password_hash", "full_name", "role",
        "student_id", "phone", "department", "is_active", "created_at",
    },
    "categories": {"category_id", "category_name", "description", "icon", "created_at"},
    "food_items": {
        "food_id", "category_id", "food_name", "description", "price", "image",
        "is_veg", "is_available", "is_featured", "prep_time_min", "created_at",
    },
    "cart_items": {"cart_id", "user_id", "food_id", "quantity", "added_at"},
    "orders": {
        "order_id", "order_code", "token_no", "user_id", "subtotal", "tax", "total",
        "status", "payment_method", "payment_status", "pickup_slot", "notes",
        "created_at", "updated_at",
    },
    "order_items": {
        "order_item_id", "order_id", "food_id", "food_name", "unit_price",
        "quantity", "line_total",
    },
    "payments": {
        "payment_id", "order_id", "method", "amount", "status", "transaction_ref",
        "detail", "created_at",
    },
    "order_status_log": {"log_id", "order_id", "status", "changed_at"},
    "contact_messages": {
        "message_id", "name", "email", "phone", "subject", "message", "created_at",
    },
}


def main():
    if len(sys.argv) > 1 and sys.argv[1] != "--check":
        print("Usage: python init_db.py --check")
        return 2

    connection = None
    try:
        connection = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            port=Config.MYSQL_PORT,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DB,
            connection_timeout=Config.MYSQL_CONNECT_TIMEOUT,
            charset=Config.MYSQL_CHARSET,
        )
        cursor = connection.cursor()
        cursor.execute(
            """SELECT table_name, column_name
               FROM information_schema.columns
               WHERE table_schema = %s""",
            (Config.MYSQL_DB,),
        )
        actual_columns = {}
        for table_name, column_name in cursor.fetchall():
            actual_columns.setdefault(table_name, set()).add(column_name)
        cursor.close()

        missing = []
        for table_name, expected_columns in REQUIRED_COLUMNS.items():
            if table_name not in actual_columns:
                missing.append(f"missing table {table_name}")
                continue
            for column_name in sorted(expected_columns - actual_columns[table_name]):
                missing.append(f"missing column {table_name}.{column_name}")

        if missing:
            print(f"Connected to MySQL database '{Config.MYSQL_DB}', but its schema is incomplete:")
            for item in missing:
                print(f"  - {item}")
            print("No changes were made. Compare the existing schema with database.sql before deciding what to do.")
            return 1

        print(f"MySQL connection and required schema are OK: {Config.MYSQL_DB}")
        return 0
    except mysql.connector.Error as error:
        print(f"Could not connect to MySQL database '{Config.MYSQL_DB}': {error}")
        print("Check that MySQL is running and backend/.env has the correct credentials.")
        return 1
    finally:
        if connection is not None and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
