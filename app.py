import os
import sqlite3
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for, session, flash, g

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "local-development-only"),
    DATABASE=os.environ.get("DATABASE", str(Path(app.instance_path) / "shop.sqlite3")),
)
PRODUCTS = [
    {"id": 1, "name": "Керамическая кружка", "category": "Для дома", "price": 890, "art": "mug", "color": "peach"},
    {"id": 2, "name": "Настольная лампа", "category": "Освещение", "price": 3490, "art": "lamp", "color": "cream"},
    {"id": 3, "name": "Блокнот в точку", "category": "Канцелярия", "price": 690, "art": "book", "color": "sage"},
    {"id": 4, "name": "Текстильная сумка", "category": "Аксессуары", "price": 1290, "art": "bag", "color": "lavender"},
]
BY_ID = {p["id"]: p for p in PRODUCTS}

def db():
    if "db" not in g:
        path = Path(app.config["DATABASE"])
        path.parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(path)
        g.db.row_factory = sqlite3.Row
        g.db.execute("""CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            phone TEXT NOT NULL, items TEXT NOT NULL, total INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    return g.db

@app.teardown_appcontext
def close_db(error):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()

def cart_items():
    cart = session.get("cart", {})
    return [{"product": p, "quantity": int(cart[str(p["id"])])}
            for p in PRODUCTS if str(p["id"]) in cart]

@app.template_filter("rub")
def rub(value):
    return f"{value:,}".replace(",", " ") + " ₽"

@app.context_processor
def cart_count():
    return {"cart_count": sum(item["quantity"] for item in cart_items())}

@app.get("/")
def index():
    category = request.args.get("category", "")
    products = [p for p in PRODUCTS if not category or p["category"] == category]
    return render_template("index.html", products=products, categories=[p["category"] for p in PRODUCTS], selected=category)

@app.post("/cart/add/<int:product_id>")
def add(product_id):
    if product_id not in BY_ID:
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
        for p in PRODUCTS:
            try:
                qty = int(request.form.get(str(p["id"]), 0))
            except ValueError:
                qty = 0
            if qty > 0:
                updated[str(p["id"])] = min(qty, 99)
        session["cart"] = updated
        return redirect(url_for("cart"))
    items = cart_items()
    return render_template("cart.html", items=items, total=sum(i["product"]["price"] * i["quantity"] for i in items))

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    import json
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
            connection = db()
            cursor = connection.execute("INSERT INTO orders (name, phone, items, total) VALUES (?, ?, ?, ?)",
                                        (name, phone, json.dumps(items, ensure_ascii=False), total))
            connection.commit()
            order_id = cursor.lastrowid
            session.pop("cart", None)
            return render_template("success.html", order_id=order_id)
    return render_template("checkout.html", items=items, total=total)
