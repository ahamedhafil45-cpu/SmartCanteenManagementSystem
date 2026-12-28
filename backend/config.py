"""
config.py
Configuration for the Smart Canteen Management System.

Database settings are read from environment variables or from `backend/.env`.
The app connects directly to the configured MySQL database and does not fall
back to local storage.
"""

import os
from decimal import Decimal

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)

load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    # Session signing key. Set SECRET_KEY in .env for anything beyond local use.
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

    # ---------------- MySQL ----------------
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DB = os.environ.get("MYSQL_DB", "smart_canteen")
    MYSQL_CONNECT_TIMEOUT = 5
    MYSQL_CHARSET = "utf8mb4"

    # ---------------- Sessions ----------------
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8   # 8 hours
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # ---------------- Uploads (food photos) ----------------
    UPLOAD_FOLDER = os.path.join(PROJECT_ROOT, "frontend", "static", "uploads")
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024       # 4 MB
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

    # ---------------- Canteen rules ----------------
    CANTEEN_NAME = "Smart Canteen"
    TAX_RATE = Decimal("0.05")                 # 5% GST
    TAX_LABEL = "GST (5%)"
    CANTEEN_OPEN = (0, 0)                      # Open 24/7 for demo & testing
    CANTEEN_CLOSE = (23, 59)                   # Open 24/7 for demo & testing
    MAX_QTY_PER_ITEM = 10

    # ---------------- Developer workspace ----------------
    ENABLE_WORKSPACE = os.environ.get("ENABLE_WORKSPACE", "1") == "1"
    PROJECT_ROOT = PROJECT_ROOT
