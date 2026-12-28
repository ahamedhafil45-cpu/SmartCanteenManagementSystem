"""
routes/main.py
Public home page, contact page, and general site routes.
"""

from datetime import date
import mysql.connector
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from models.category import CategoryModel
from models.food import FoodModel
from models.order import OrderModel
from models.report import ReportModel
from models.contact import ContactModel

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    featured = FoodModel.featured(8)
    categories = CategoryModel.get_all()
    today = ReportModel.summary(date.today())
    return render_template(
        "index.html",
        featured=featured,
        categories=categories,
        menu_count=FoodModel.count(only_available=True),
        orders_today=today["orders"],
    )


@main_bp.route("/dashboard")
def dashboard():
    """Smart dashboard route that redirects to the appropriate role dashboard."""
    role = session.get("user_role")
    if role == "admin":
        return redirect(url_for("admin.dashboard"))
    elif role == "student":
        return redirect(url_for("student.dashboard"))
    flash("Please log in to access your dashboard.", "info")
    return redirect(url_for("auth.login", next=url_for("main.dashboard")))


@main_bp.route("/contact", methods=["GET", "POST"])
def contact():
    """Contact page with canteen information and interactive feedback/inquiry form."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        subject = request.form.get("subject", "").strip()
        message = request.form.get("message", "").strip()

        errors = []
        if not name:
            errors.append("Please enter your name.")
        if not email or "@" not in email:
            errors.append("Please enter a valid email address.")
        if not subject:
            errors.append("Please enter a subject.")
        if not message:
            errors.append("Please enter your message.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("contact.html", form=request.form)

        ContactModel.create(name, email, phone, subject, message)
        flash(f"Thank you, {name}! Your message has been received. Our canteen team will respond soon.", "success")
        return redirect(url_for("main.contact"))

    return render_template("contact.html", form={})


@main_bp.app_errorhandler(404)
def not_found(_e):
    return render_template("errors/404.html"), 404


@main_bp.app_errorhandler(413)
def too_large(_e):
    return render_template("errors/404.html", message="That file is too large. Please upload an image under 4 MB."), 413


@main_bp.app_errorhandler(mysql.connector.Error)
def database_unavailable(err):
    """MySQL is stopped, credentials are wrong, or the schema is unavailable."""
    return render_template("errors/db.html", detail=str(err)), 503
