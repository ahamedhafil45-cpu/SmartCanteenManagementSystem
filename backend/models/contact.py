"""
models/contact.py
Data access for contact messages submitted via the Contact page.
"""

from models.db import fetch_all, fetch_one, execute, scalar


class ContactModel:
    @staticmethod
    def create(name, email, phone, subject, message):
        """Save a new contact message to the database."""
        return execute(
            """INSERT INTO contact_messages (name, email, phone, subject, message)
               VALUES (%s, %s, %s, %s, %s)""",
            (name, email, phone or None, subject, message),
        )

    @staticmethod
    def get_all(limit=100):
        """Retrieve recent contact messages."""
        return fetch_all(
            """SELECT * FROM contact_messages
               ORDER BY created_at DESC
               LIMIT %s""",
            (limit,),
        )

    @staticmethod
    def get_by_id(message_id):
        """Retrieve one message by id."""
        return fetch_one("SELECT * FROM contact_messages WHERE message_id = %s", (message_id,))

    @staticmethod
    def count():
        """Count total contact messages."""
        return scalar("SELECT COUNT(*) FROM contact_messages")
