"""
routes/admin_foods.py
Admin: food menu management and food categories.
"""

from decimal import Decimal, InvalidOperation

from flask import Blueprint, flash, redirect, render_template, request, url_for

from models.category import CategoryModel
from models.food import FoodModel
from utils import admin_required, parse_int, save_food_image

admin_foods_bp = Blueprint("admin_foods", __name__, url_prefix="/admin")

ICON_CHOICES = [
    ("fa-sun", "Sun (breakfast)"), ("fa-bowl-rice", "Rice bowl"), ("fa-burger", "Burger"),
    ("fa-cookie-bite", "Snack"), ("fa-mug-hot", "Hot drink"), ("fa-ice-cream", "Ice cream"),
    ("fa-pizza-slice", "Pizza"), ("fa-bread-slice", "Bread"), ("fa-drumstick-bite", "Drumstick"),
    ("fa-fish", "Fish"), ("fa-carrot", "Veggies"), ("fa-lemon", "Lemon"), ("fa-cake-candles", "Cake"),
    ("fa-utensils", "Cutlery"),
]


# ------------------------------------------------------------------ foods
def _read_food_form(existing=None):
    """Validate the food form. Returns (data, errors)."""
    f = request.form
    errors = []
    data = {
        "category_id": parse_int(f.get("category_id")),
        "food_name": f.get("food_name", "").strip(),
        "description": f.get("description", "").strip(),
        "is_veg": 1 if f.get("is_veg", "1") == "1" else 0,
        "is_available": 1 if f.get("is_available") else 0,
        "is_featured": 1 if f.get("is_featured") else 0,
        "prep_time_min": parse_int(f.get("prep_time_min"), 10, 1, 120),
        "image": existing["image"] if existing else None,
    }
    try:
        data["price"] = Decimal(f.get("price", "").strip())
        if not Decimal("1") <= data["price"] <= Decimal("5000"):
            errors.append("Price must be between ₹1 and ₹5000.")
    except InvalidOperation:
        data["price"] = Decimal("0")
        errors.append("Enter the price as a number, for example 45 or 49.50.")

    if not data["food_name"]:
        errors.append("Food name is required.")
    elif len(data["food_name"]) > 100:
        errors.append("Food name is too long (100 characters max).")
    if len(data["description"]) > 255:
        errors.append("Description is too long (255 characters max).")
    if not data["category_id"] or not CategoryModel.get_by_id(data["category_id"]):
        errors.append("Choose a category.")

    upload = request.files.get("image")
    if upload and upload.filename:
        try:
            data["image"] = save_food_image(upload)
        except ValueError as exc:
            errors.append(str(exc))
    return data, errors


@admin_foods_bp.route("/foods")
@admin_required
def foods():
    q = request.args.get("q", "").strip()
    category_id = parse_int(request.args.get("category"))
    availability = request.args.get("availability", "")
    rows = FoodModel.get_all(q or None, category_id, None, only_available=False, sort="name")
    if availability == "available":
        rows = [r for r in rows if r["is_available"]]
    elif availability == "soldout":
        rows = [r for r in rows if not r["is_available"]]
    return render_template(
        "admin/foods.html", foods=rows, categories=CategoryModel.get_all(),
        q=q, category_id=category_id, availability=availability,
    )


@admin_foods_bp.route("/foods/add", methods=["GET", "POST"])
@admin_required
def food_add():
    food = {"is_veg": 1, "is_available": 1, "is_featured": 0, "prep_time_min": 10}
    if request.method == "POST":
        data, errors = _read_food_form()
        if errors:
            for e in errors:
                flash(e, "danger")
            food = {**data, "price": request.form.get("price", "")}
        else:
            FoodModel.create(data)
            flash(f"{data['food_name']} added to the menu.", "success")
            return redirect(url_for("admin_foods.foods"))
    return render_template("admin/food_form.html", food=food, categories=CategoryModel.get_all(), editing=False)


@admin_foods_bp.route("/foods/<int:food_id>/edit", methods=["GET", "POST"])
@admin_required
def food_edit(food_id):
    food = FoodModel.get_by_id(food_id)
    if not food:
        flash("That menu item does not exist.", "warning")
        return redirect(url_for("admin_foods.foods"))
    if request.method == "POST":
        data, errors = _read_food_form(existing=food)
        if errors:
            for e in errors:
                flash(e, "danger")
            food = {**food, **data, "price": request.form.get("price", "")}
        else:
            FoodModel.update(food_id, data)
            flash(f"{data['food_name']} updated.", "success")
            return redirect(url_for("admin_foods.foods"))
    return render_template("admin/food_form.html", food=food, categories=CategoryModel.get_all(), editing=True)


@admin_foods_bp.route("/foods/<int:food_id>/toggle", methods=["POST"])
@admin_required
def food_toggle(food_id):
    food = FoodModel.get_by_id(food_id)
    if food:
        FoodModel.set_available(food_id, not food["is_available"])
        flash(f"{food['food_name']} is now {'sold out' if food['is_available'] else 'available'}.", "success")
    return redirect(request.referrer or url_for("admin_foods.foods"))


@admin_foods_bp.route("/foods/<int:food_id>/delete", methods=["POST"])
@admin_required
def food_delete(food_id):
    food = FoodModel.get_by_id(food_id)
    if food:
        FoodModel.delete(food_id)
        flash(f"{food['food_name']} was deleted. Past orders keep their record.", "success")
    return redirect(url_for("admin_foods.foods"))


# ------------------------------------------------------------------ categories
@admin_foods_bp.route("/categories", methods=["GET", "POST"])
@admin_required
def categories():
    if request.method == "POST":
        name = request.form.get("category_name", "").strip()
        if not name:
            flash("Category name is required.", "danger")
        elif CategoryModel.get_by_name(name):
            flash("A category with that name already exists.", "danger")
        else:
            CategoryModel.create(name[:60], request.form.get("description", "").strip()[:255],
                                 request.form.get("icon", "fa-utensils"))
            flash(f"Category “{name}” created.", "success")
        return redirect(url_for("admin_foods.categories"))
    return render_template("admin/categories.html", categories=CategoryModel.get_all(), icons=ICON_CHOICES)


@admin_foods_bp.route("/categories/<int:category_id>/edit", methods=["POST"])
@admin_required
def category_edit(category_id):
    name = request.form.get("category_name", "").strip()
    other = CategoryModel.get_by_name(name) if name else None
    if not CategoryModel.get_by_id(category_id):
        flash("That category does not exist.", "warning")
    elif not name:
        flash("Category name is required.", "danger")
    elif other and other["category_id"] != category_id:
        flash("Another category already uses that name.", "danger")
    else:
        CategoryModel.update(category_id, name[:60], request.form.get("description", "").strip()[:255],
                             request.form.get("icon", "fa-utensils"))
        flash("Category updated.", "success")
    return redirect(url_for("admin_foods.categories"))


@admin_foods_bp.route("/categories/<int:category_id>/delete", methods=["POST"])
@admin_required
def category_delete(category_id):
    category = CategoryModel.get_by_id(category_id)
    if not category:
        flash("That category does not exist.", "warning")
    elif CategoryModel.item_count(category_id):
        flash(f"“{category['category_name']}” still has food items. Move or delete them first.", "warning")
    else:
        CategoryModel.delete(category_id)
        flash("Category deleted.", "success")
    return redirect(url_for("admin_foods.categories"))
