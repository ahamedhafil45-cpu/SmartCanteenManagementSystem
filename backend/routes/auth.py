"""
routes/auth.py
Registration, login, logout, profile and password change.
"""

import re
from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from models.user import UserModel
from utils import home_for_role, login_required

auth_bp = Blueprint("auth", __name__)

PASSWORD_REGEX = re.compile(r"^(?=.*[A-Za-z])(?=.*\d).{6,}$")   # letters + digits, 6+ chars
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_REGEX = re.compile(r"^[A-Za-z0-9_.]{3,30}$")
PHONE_REGEX = re.compile(r"^\+?\d[\d\s-]{7,14}$")


def _safe_next(target):
    """Only follow redirects that stay on this site."""
    if not target:
        return None
    parsed = urlparse(target)
    if parsed.netloc or parsed.scheme or not target.startswith("/") or target.startswith("//"):
        return None
    return target


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(home_for_role(session.get("user_role")))

    if request.method == "POST":
        identifier = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        next_url = request.form.get("next", "")

        if not identifier and not password:
            flash("Please enter your username and password.", "danger")
            return render_template("auth/login.html", username=identifier, next=next_url), 400
        if not identifier:
            flash("Please enter your username or email.", "danger")
            return render_template("auth/login.html", username=identifier, next=next_url), 400
        if not password:
            flash("Please enter your password.", "danger")
            return render_template("auth/login.html", username=identifier, next=next_url), 400

        user = UserModel.get_by_login(identifier)

        if user and user["is_active"] and check_password_hash(user["password_hash"], password):
            session.clear()
            session.permanent = True
            session["user_id"] = user["user_id"]
            session["user_name"] = user["full_name"]
            session["user_email"] = user["email"]
            session["user_role"] = user["role"]
            flash(f"Welcome back, {user['full_name'].split()[0]}!", "success")
            return redirect(_safe_next(next_url) or home_for_role(user["role"]))

        flash("Incorrect username or password.", "danger")
        return render_template("auth/login.html", username=identifier, next=next_url), 401

    return render_template("auth/login.html", next=request.args.get("next", ""))


@auth_bp.route("/demo/student")
def demo_student():
    """One-click instant login as demo student."""
    user = UserModel.get_by_login("student")
    if user:
        session.clear()
        session.permanent = True
        session["user_id"] = user["user_id"]
        session["user_name"] = user["full_name"]
        session["user_email"] = user["email"]
        session["user_role"] = user["role"]
        flash(f"Logged in as Demo Student ({user['full_name']}).", "success")
        return redirect(url_for("student.dashboard"))
    flash("Demo student account not found.", "danger")
    return redirect(url_for("auth.login"))


@auth_bp.route("/demo/admin")
def demo_admin():
    """One-click instant login as demo admin."""
    user = UserModel.get_by_login("admin")
    if user:
        session.clear()
        session.permanent = True
        session["user_id"] = user["user_id"]
        session["user_name"] = user["full_name"]
        session["user_email"] = user["email"]
        session["user_role"] = user["role"]
        flash(f"Logged in as Canteen Admin ({user['full_name']}).", "success")
        return redirect(url_for("admin.dashboard"))
    flash("Demo admin account not found.", "danger")
    return redirect(url_for("auth.login"))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(home_for_role(session.get("user_role")))

    form = {}
    if request.method == "POST":
        form = {k: request.form.get(k, "").strip() for k in
                ("full_name", "student_id", "username", "email", "phone", "department")}
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        errors = []

        if not all([form["full_name"], form["student_id"], form["username"], form["email"], password]):
            errors.append("Please fill in your name, student ID, username, email and password.")
        if form["username"] and not USERNAME_REGEX.match(form["username"]):
            errors.append("Username must be 3-30 characters: letters, numbers, dot or underscore.")
        if form["email"] and not EMAIL_REGEX.match(form["email"]):
            errors.append("Enter a valid email address.")
        if form["phone"] and not PHONE_REGEX.match(form["phone"]):
            errors.append("Enter a valid phone number, or leave it empty.")
        if password != confirm:
            errors.append("The two passwords do not match.")
        elif password and not PASSWORD_REGEX.match(password):
            errors.append("Password needs at least 6 characters with letters and numbers.")
        if form["username"] and UserModel.get_by_username(form["username"]):
            errors.append("That username is taken. Try another one.")
        if form["email"] and UserModel.get_by_email(form["email"]):
            errors.append("An account with this email already exists.")
        if form["student_id"] and UserModel.get_by_student_id(form["student_id"]):
            errors.append("This student ID is already registered.")

        if errors:
            for message in errors:
                flash(message, "danger")
            return render_template("auth/register.html", form=form), 400

        UserModel.create(
            form["username"], form["email"], generate_password_hash(password), form["full_name"],
            role="student", student_id=form["student_id"], phone=form["phone"] or None,
            department=form["department"] or None,
        )
        flash("Account created. You can log in now.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user = UserModel.get_by_id(session["user_id"])
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        department = request.form.get("department", "").strip()

        if not full_name or not EMAIL_REGEX.match(email):
            flash("Name and a valid email are required.", "danger")
        elif phone and not PHONE_REGEX.match(phone):
            flash("Enter a valid phone number, or leave it empty.", "danger")
        else:
            other = UserModel.get_by_email(email)
            if other and other["user_id"] != user["user_id"]:
                flash("That email belongs to another account.", "danger")
            else:
                UserModel.update_profile(user["user_id"], full_name, email, phone, department)
                session["user_name"] = full_name
                session["user_email"] = email
                flash("Profile updated.", "success")
                return redirect(url_for("auth.profile"))
        user.update({"full_name": full_name, "email": email, "phone": phone, "department": department})
    return render_template("auth/profile.html", user=user)


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        current = request.form.get("current_password", "")
        new = request.form.get("new_password", "")
        confirm = request.form.get("confirm_password", "")
        user = UserModel.get_by_id(session["user_id"])

        if not check_password_hash(user["password_hash"], current):
            flash("Your current password is not correct.", "danger")
        elif new != confirm:
            flash("The new passwords do not match.", "danger")
        elif not PASSWORD_REGEX.match(new):
            flash("Password needs at least 6 characters with letters and numbers.", "danger")
        else:
            UserModel.update_password(user["user_id"], generate_password_hash(new))
            flash("Password changed.", "success")
            return redirect(url_for("auth.profile"))
        return redirect(url_for("auth.change_password"))
    return render_template("auth/change_password.html")
