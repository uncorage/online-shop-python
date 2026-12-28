import json
import os
import secrets
import sqlite3
import uuid
from functools import wraps
from pathlib import Path
from urllib.parse import urlsplit

import click
from flask import Flask, flash, redirect, render_template, request, send_from_directory, session, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import URL

app = Flask(__name__)
database_url = os.environ.get("DATABASE_URL") or URL.create(
    "postgresql+psycopg",
    username=os.environ.get("PGUSER", "shop"),
    password=os.environ.get("PGPASSWORD", "shop"),
    host=os.environ.get("PGHOST", "localhost"),
    port=int(os.environ.get("PGPORT", "5432")),
    database=os.environ.get("PGDATABASE", "shop"),
)
if isinstance(database_url, str) and database_url.startswith("postgresql://"):
    database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "local-development-only"),
    SQLALCHEMY_DATABASE_URI=database_url,
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    ADMIN_PASSWORD=os.environ.get("ADMIN_PASSWORD", ""),
    UPLOAD_FOLDER=os.environ.get("UPLOAD_FOLDER", str(Path(app.instance_path) / "uploads")),
    MAX_CONTENT_LENGTH=25 * 1024 * 1024,
)
db = SQLAlchemy(app)
csrf = CSRFProtect(app)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Integer, nullable=False)
    art = db.Column(db.String(20), nullable=False, default="mug")
    color = db.Column(db.String(20), nullable=False, default="peach")
    image = db.Column(db.String(300), default="")
    description = db.Column(db.Text, nullable=False, default="", server_default="")
    photos = db.relationship("ProductPhoto", backref="product", cascade="all, delete-orphan", order_by="ProductPhoto.id")
    active = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())

    def as_dict(self):
        return {key: getattr(self, key) for key in ("id", "name", "category", "price", "art", "color", "image")}

class ProductPhoto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    image = db.Column(db.String(300), nullable=False)

class Slide(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    text = db.Column(db.String(500), default="")
    image = db.Column(db.String(300), default="")
    link = db.Column(db.String(500), default="")
    position = db.Column(db.Integer, nullable=False, default=0)
    active = db.Column(db.Boolean, nullable=False, default=True)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(40), nullable=False)
    items = db.Column(db.Text, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)
    legacy_id = db.Column(db.Integer, unique=True)
    status = db.Column(db.String(20), nullable=False, default="pending", server_default="pending")

ARTS = ("mug", "lamp", "book", "bag")
COLOR_LABELS = {"peach": "Персиковый", "cream": "Кремовый", "sage": "Шалфейный", "lavender": "Лавандовый"}
STATUSES = {"pending": "В ожидании", "rejected": "Отклонён", "shipped": "Отправлен"}

def cart_items():
    quantities = session.get("cart", {})
    products = db.session.scalars(db.select(Product).order_by(Product.id)).all() if quantities else []
    return [{"product": p.as_dict(), "quantity": int(quantities[str(p.id)])}
            for p in products if str(p.id) in quantities]

@app.template_filter("rub")
def rub(value):
    return f"{value:,}".replace(",", " ") + " ₽"

@app.context_processor
def cart_count():
    return {"cart_count": sum(item["quantity"] for item in cart_items())}

@app.get("/")
def index():
    category = request.args.get("category", "")
    all_products = db.session.scalars(db.select(Product).where(Product.active.is_(True)).order_by(Product.id)).all()
    products = [p for p in all_products if not category or p.category == category]
    slides = db.session.scalars(db.select(Slide).where(Slide.active.is_(True)).order_by(Slide.position, Slide.id)).all()
    return render_template("index.html", products=products, categories=list(dict.fromkeys(p.category for p in all_products)),
                           selected=category, slides=slides, color_labels=COLOR_LABELS,
                           galleries={p.id: product_gallery(p) for p in products})

@app.post("/cart/add/<int:product_id>")
def add(product_id):
    product = db.session.get(Product, product_id)
    if not product or not product.active:
        return redirect(url_for("index"))
    cart = dict(session.get("cart", {}))
    key = str(product_id)
    cart[key] = min(int(cart.get(key, 0)) + 1, 99)
    session["cart"] = cart
    flash("Добавлено в корзину")
    return redirect(url_for("index"))

@app.route("/cart", methods=["GET", "POST"])
def cart():
    if request.method == "POST":
        updated = {}
        for item in cart_items():
            key = str(item["product"]["id"])
            try:
                qty = int(request.form.get(key, 0))
            except ValueError:
                qty = 0
            if qty > 0:
                updated[key] = min(qty, 99)
        session["cart"] = updated
        return redirect(url_for("cart"))
    items = cart_items()
    return render_template("cart.html", items=items, total=sum(i["product"]["price"] * i["quantity"] for i in items))

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    items = cart_items()
    if not items:
        return redirect(url_for("cart"))
    total = sum(i["product"]["price"] * i["quantity"] for i in items)
    if request.method == "POST":
        name = request.form.get("name", "").strip()[:120]
        phone = request.form.get("phone", "").strip()[:40]
        if not name or not phone:
            flash("Укажите имя и телефон")
        else:
            order = Order(name=name, phone=phone, items=json.dumps(items, ensure_ascii=False), total=total)
            db.session.add(order)
            db.session.commit()
            session.pop("cart", None)
            return render_template("success.html", order_id=order.id)
    return render_template("checkout.html", items=items, total=total)

def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        expected = app.config["ADMIN_PASSWORD"]
        supplied = request.form.get("password", "")
        if expected and secrets.compare_digest(supplied.encode(), expected.encode()):
            session["admin"] = True
            return redirect(url_for("admin"))
        flash("Неверный пароль или админка не настроена")
    return render_template("admin_login.html")

@app.post("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("index"))

@app.get("/admin", strict_slashes=False)
@admin_required
def admin():
    return render_template("admin.html")

@app.get("/admin/products", strict_slashes=False)
@admin_required
def admin_products():
    products = db.session.scalars(db.select(Product).order_by(Product.id)).all()
    return render_template("admin_products.html", products=products)

@app.get("/admin/slides", strict_slashes=False)
@admin_required
def admin_slides():
    slides = db.session.scalars(db.select(Slide).order_by(Slide.position, Slide.id)).all()
    return render_template("admin_slides.html", slides=slides)

def order_lines(raw_items):
    """Read the product snapshots saved when an order was placed."""
    try:
        items = json.loads(raw_items)
    except (TypeError, ValueError):
        return []
    if not isinstance(items, list):
        return []
    lines = []
    for item in items:
        if not isinstance(item, dict):
            continue
        product = item.get("product")
        if not isinstance(product, dict):
            continue
        lines.append({"id": product.get("id"), "name": product.get("name", ""),
                      "quantity": item.get("quantity", 0)})
    return lines

@app.get("/admin/orders", strict_slashes=False)
@admin_required
def admin_orders():
    orders = db.session.scalars(db.select(Order).order_by(Order.id.desc()).limit(100)).all()
    return render_template("admin_orders.html", orders=orders, statuses=STATUSES,
                           lines_by_order={order.id: order_lines(order.items) for order in orders})

@app.post("/admin/orders/<int:item_id>/status")
@admin_required
def order_status(item_id):
    order = db.get_or_404(Order, item_id)
    status = request.form.get("status")
    if status not in STATUSES:
        flash("Выберите статус заказа")
    else:
        order.status = status
        db.session.commit()
    return redirect(url_for("admin_orders"))

def validate_image(upload):
    if not upload or not upload.filename:
        return
    ext = Path(upload.filename).suffix.lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
        raise ValueError("Выберите JPG, PNG, WebP или GIF")
    upload.stream.seek(0, os.SEEK_END)
    size = upload.stream.tell()
    upload.stream.seek(0)
    if size > 5 * 1024 * 1024:
        raise ValueError("Фото должно быть не больше 5 МБ")

def save_upload(upload):
    validate_image(upload)
    ext = Path(upload.filename).suffix.lower()
    folder = Path(app.config["UPLOAD_FOLDER"])
    folder.mkdir(parents=True, exist_ok=True)
    name = uuid.uuid4().hex + ext
    upload.save(folder / name)
    return url_for("uploaded_file", filename=name)

def save_image(existing):
    upload = request.files.get("image_file")
    return save_upload(upload) if upload and upload.filename else existing

def product_gallery(product):
    images = [product.image] if product.image else []
    for photo in product.photos:
        if photo.image not in images:
            images.append(photo.image)
    return images

@app.get("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

@app.route("/admin/products/new", methods=["GET", "POST"])
@app.route("/admin/products/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def product_edit(item_id=None):
    product = db.get_or_404(Product, item_id) if item_id else Product(art="mug", color="", image="", active=True)
    categories = db.session.scalars(db.select(Product.category).distinct().order_by(Product.category)).all()
    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()[:160]
            category = request.form.get("category", "").strip()
            if category == "__new__":
                category = request.form.get("new_category", "").strip()
            color = request.form.get("color", "").strip()
            price = int(request.form.get("price", ""))
            art = request.form.get("art")
            if not name or not category or len(category) > 100 or not color or len(color) > 20 or not 0 <= price <= 2_000_000_000 or art not in ARTS:
                raise ValueError("Проверьте поля товара")
            description = request.form.get("description", "").strip()[:5000]
            cover_upload = request.files.get("image_file")
            gallery_uploads = [f for f in request.files.getlist("gallery_files") if f and f.filename]
            for upload in [cover_upload, *gallery_uploads]:
                validate_image(upload)
            cover_choice = request.form.get("cover_choice", "current")
            chosen = next((photo for photo in product.photos if str(photo.id) == cover_choice), None)
            previous_cover = product.image or ""
            image = chosen.image if chosen else previous_cover
            if cover_upload and cover_upload.filename:
                image = save_upload(cover_upload)
            new_images = [save_upload(upload) for upload in gallery_uploads]
            if not image and new_images:
                image = new_images.pop(0)
            if chosen and chosen.image == image:
                product.photos.remove(chosen)
            if previous_cover and previous_cover != image and not any(p.image == previous_cover for p in product.photos):
                product.photos.append(ProductPhoto(image=previous_cover))
            for photo_image in new_images:
                product.photos.append(ProductPhoto(image=photo_image))
            product.image, product.description = image, description
            product.name, product.category, product.price = name, category, price
            product.art, product.color = art, color
            db.session.add(product)
            db.session.commit()
            return redirect(url_for("admin_products"))
        except ValueError as error:
            flash(str(error) if str(error) == "Выберите JPG, PNG, WebP или GIF" else "Проверьте поля товара")
    return render_template("product_edit.html", product=product, arts=ARTS, categories=categories,
                           color_labels=COLOR_LABELS)

@app.route("/admin/slides/new", methods=["GET", "POST"])
@app.route("/admin/slides/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def slide_edit(item_id=None):
    slide = db.get_or_404(Slide, item_id) if item_id else Slide(position=0, active=True, text="", image="", link="")
    if request.method == "POST":
        try:
            title = request.form.get("title", "").strip()
            text = request.form.get("text", "").strip()
            if len(title.split()) > 8 or len(text.split()) > 20:
                flash("Заголовок должен содержать до 8 слов, текст — до 20")
                return render_template("slide_edit.html", slide=slide)
            if len(title) > 160 or len(text) > 500:
                raise ValueError()
            position = int(request.form.get("position", "0"))
            link = request.form.get("link", "").strip()[:500]
            parsed = urlsplit(link)
            if not title or abs(position) > 1000000 or (link and not (
                (link.startswith("/") and not link.startswith("//") and "\\" not in link)
                or (parsed.scheme in ("http", "https") and parsed.netloc)
            )):
                raise ValueError()
            image = save_image(slide.image or "")
            slide.title, slide.text = title, text
            slide.position, slide.link = position, link
            slide.active, slide.image = request.form.get("active") == "active", image
            db.session.add(slide)
            db.session.commit()
            return redirect(url_for("admin_slides"))
        except ValueError:
            flash("Проверьте заголовок, ссылку, порядок и формат изображения")
    return render_template("slide_edit.html", slide=slide)

@app.post("/admin/products/<int:item_id>/activity")
@admin_required
def product_activity(item_id):
    product = db.get_or_404(Product, item_id)
    activity = request.form.get("active")
    if activity not in ("active", "inactive"):
        flash("Выберите активность товара")
    else:
        product.active = activity == "active"
        db.session.commit()
    return redirect(url_for("admin_products"))

@app.post("/admin/products/<int:item_id>/delete")
@admin_required
def product_delete(item_id):
    db.session.delete(db.get_or_404(Product, item_id))
    db.session.commit()
    return redirect(url_for("admin_products"))

@app.post("/admin/slides/<int:item_id>/delete")
@admin_required
def slide_delete(item_id):
    db.session.delete(db.get_or_404(Slide, item_id))
    db.session.commit()
    return redirect(url_for("admin_slides"))

@app.cli.command("init-db")
def init_db():
    """Create tables and add missing activity and order status fields."""
    db.create_all()
    columns = {column["name"] for column in db.inspect(db.engine).get_columns("product")}
    if "active" not in columns:
        db.session.execute(db.text("ALTER TABLE product ADD COLUMN active BOOLEAN NOT NULL DEFAULT true"))
    if "description" not in columns:
        db.session.execute(db.text("ALTER TABLE product ADD COLUMN description TEXT NOT NULL DEFAULT ''"))
    order_columns = {column["name"] for column in db.inspect(db.engine).get_columns("order")}
    if "status" not in order_columns:
        db.session.execute(db.text("""ALTER TABLE "order" ADD COLUMN status VARCHAR(20) NOT NULL DEFAULT 'pending'"""))
    db.session.commit()
    click.echo("Таблицы созданы")

@app.cli.command("seed-db")
def seed_db():
    """Add example products and a slide to an empty catalog."""
    db.create_all()
    if not db.session.scalar(db.select(Product.id).limit(1)):
        for name, category, price, art, color in [
            ("Керамическая кружка", "Для дома", 890, "mug", "peach"),
            ("Настольная лампа", "Освещение", 3490, "lamp", "cream"),
            ("Блокнот в точку", "Канцелярия", 690, "book", "sage"),
            ("Текстильная сумка", "Аксессуары", 1290, "bag", "lavender"),
        ]:
            db.session.add(Product(name=name, category=category, price=price, art=art, color=color))
    if not db.session.scalar(db.select(Slide.id).limit(1)):
        db.session.add(Slide(title="Вещи с характером", text="Простые предметы для дома, работы и прогулок.", link="/#catalog"))
    db.session.commit()
    click.echo("Примеры добавлены")

@app.cli.command("import-sqlite")
@click.argument("filename", type=click.Path(exists=True, dir_okay=False))
def import_sqlite(filename):
    """Import orders from the previous SQLite version."""
    db.create_all()
    with sqlite3.connect(f"file:{Path(filename).resolve()}?mode=ro", uri=True) as source:
        for row in source.execute("SELECT id, name, phone, items, total, created_at FROM orders"):
            if not db.session.scalar(db.select(Order.id).where(Order.legacy_id == row[0])):
                from datetime import datetime
                db.session.add(Order(legacy_id=row[0], name=row[1], phone=row[2], items=row[3], total=row[4],
                                     created_at=datetime.fromisoformat(row[5])))
    db.session.commit()
    click.echo("Заказы импортированы")
