"""
models/user.py
Data access for the `users` table (students and admins).
"""

from models.db import fetch_all, fetch_one, execute, scalar


class UserModel:
    @staticmethod
    def get_by_id(user_id):
        return fetch_one("SELECT * FROM users WHERE user_id = %s", (user_id,))

    @staticmethod
    def get_by_username(username):
        return fetch_one("SELECT * FROM users WHERE username = %s", (username,))

    @staticmethod
    def get_by_email(email):
        return fetch_one("SELECT * FROM users WHERE email = %s", (email,))

    @staticmethod
    def get_by_login(identifier):
        """Log in with either the username or the email address (case-insensitive)."""
        return fetch_one(
            "SELECT * FROM users WHERE LOWER(username) = LOWER(%s) OR LOWER(email) = LOWER(%s) LIMIT 1",
            (identifier, identifier),
        )

    @staticmethod
    def get_by_student_id(student_id):
        return fetch_one("SELECT * FROM users WHERE student_id = %s", (student_id,))

    @staticmethod
    def create(username, email, password_hash, full_name, role="student",
               student_id=None, phone=None, department=None):
        return execute(
            """INSERT INTO users (username, email, password_hash, full_name, role,
                                  student_id, phone, department)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
            (username, email, password_hash, full_name, role, student_id, phone, department),
        )

    @staticmethod
    def update_profile(user_id, full_name, email, phone, department):
        execute(
            "UPDATE users SET full_name=%s, email=%s, phone=%s, department=%s WHERE user_id=%s",
            (full_name, email, phone or None, department or None, user_id),
        )

    @staticmethod
    def update_password(user_id, password_hash):
        execute("UPDATE users SET password_hash=%s WHERE user_id=%s", (password_hash, user_id))

    @staticmethod
    def count_students():
        return scalar("SELECT COUNT(*) FROM users WHERE role='student'")

    @staticmethod
    def list_students():
        return fetch_all("SELECT * FROM users WHERE role='student' ORDER BY full_name")
