import io
import json
import os
import unittest
import tempfile

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["ADMIN_PASSWORD"] = "test-password"
from app import app, db, Product, ProductPhoto, Slide, Order, seed_db, product_gallery

class ShopTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
        self.context = app.app_context()
        self.context.push()
        db.drop_all()
        db.create_all()
        result = app.test_cli_runner().invoke(args=["seed-db"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.client = app.test_client()

    def tearDown(self):
        db.session.remove()
        self.context.pop()

    def login(self):
        self.client.post("/admin/login", data={"password": "test-password"})

    def test_catalog_and_order(self):
        response = self.client.get("/")
        self.assertIn("Вещи с характером", response.get_data(as_text=True))
        self.assertIn("Керамическая кружка", response.get_data(as_text=True))
        product = db.session.scalar(db.select(Product).where(Product.name == "Керамическая кружка"))
        self.client.post(f"/cart/add/{product.id}")
        response = self.client.post("/checkout", data={"name": "Тест", "phone": "12345"})
        self.assertIn("Заказ принят", response.get_data(as_text=True))
        self.assertEqual(db.session.scalar(db.select(Order)).total, 890)

    def test_admin_product_and_slide(self):
        self.assertEqual(self.client.get("/admin").status_code, 302)
        self.login()
        self.assertEqual(self.client.get("/admin").status_code, 200)
        response = self.client.post("/admin/products/new", data={
            "name": "Тестовый товар", "category": "Тест", "price": "123",
            "art": "mug", "color": "sage", "image_file": (io.BytesIO(b"test"), "")
        })
        self.assertEqual(response.status_code, 302)
        product = db.session.scalar(db.select(Product).where(Product.name == "Тестовый товар"))
        self.assertEqual(product.price, 123)
        self.client.post("/admin/slides/new", data={"title": "Скидка", "text": "До воскресенья",
                                                  "position": "2", "active": "active"})
        slide = db.session.scalar(db.select(Slide).where(Slide.title == "Скидка"))
        self.assertIsNotNone(slide)
        self.assertIn("Скидка", self.client.get("/").get_data(as_text=True))
        self.client.post(f"/admin/slides/{slide.id}/delete")
        self.assertIsNone(db.session.get(Slide, slide.id))

    def test_admin_sections_and_product_status(self):
        self.login()
        for path in ("/admin", "/admin/products", "/admin/products/", "/admin/slides", "/admin/orders"):
            self.assertEqual(self.client.get(path).status_code, 200)
        product = db.session.scalar(db.select(Product).order_by(Product.id))
        self.client.post(f"/admin/products/{product.id}/edit", data={
            "name": product.name, "category": product.category, "price": str(product.price),
            "art": product.art, "color": product.color
        })
        self.client.post(f"/admin/products/{product.id}/activity", data={"active": "inactive"})
        db.session.refresh(product)
        self.assertFalse(product.active)
        self.assertNotIn(product.name, self.client.get("/").get_data(as_text=True))
        self.client.post(f"/cart/add/{product.id}")
        self.assertIn("Корзина пока пуста", self.client.get("/cart").get_data(as_text=True))

    def test_order_status(self):
        self.client.post("/cart/add/1")
        self.client.post("/checkout", data={"name": "Тест", "phone": "12345"})
        order = db.session.scalar(db.select(Order))
        self.assertEqual(order.status, "pending")
        self.assertEqual(self.client.post(f"/admin/orders/{order.id}/status", data={"status": "shipped"}).status_code, 302)
        db.session.refresh(order)
        self.assertEqual(order.status, "pending")
        self.login()
        self.client.post(f"/admin/orders/{order.id}/status", data={"status": "shipped"})
        db.session.refresh(order)
        self.assertEqual(order.status, "shipped")
        self.client.post(f"/admin/orders/{order.id}/status", data={"status": "invalid"})
        db.session.refresh(order)
        self.assertEqual(order.status, "shipped")
        self.assertIn("Отправлен", self.client.get("/admin/orders").get_data(as_text=True))

    def test_order_dialog_shows_saved_products(self):
        self.client.post("/cart/add/1")
        self.client.post("/cart", data={"1": "3"})
        self.client.post("/checkout", data={"name": "Иван", "phone": "12345"})
        self.login()
        page = self.client.get("/admin/orders").get_data(as_text=True)
        self.assertIn('<dialog id="order-', page)
        self.assertIn("ID товара", page)
        self.assertIn("Керамическая кружка", page)
        self.assertIn("<td>1</td>", page)
        self.assertIn("<td>3</td>", page)

    def test_category_selection_and_custom_color(self):
        self.login()
        form = self.client.get("/admin/products/new").get_data(as_text=True)
        self.assertIn("Для дома", form)
        self.assertIn("Добавить новую категорию", form)
        self.client.post("/admin/products/new", data={
            "name": "Ваза", "category": "__new__", "new_category": "Декор",
            "price": "1500", "art": "mug", "color": "Тёмно-синий", "active": "active"
        })
        product = db.session.scalar(db.select(Product).where(Product.name == "Ваза"))
        self.assertEqual(product.category, "Декор")
        self.assertEqual(product.color, "Тёмно-синий")
        self.assertIn("Тёмно-синий", self.client.get("/").get_data(as_text=True))
        self.assertIn("Декор", self.client.get("/admin/products/new").get_data(as_text=True))

    def test_product_gallery_and_cover(self):
        self.login()
        with tempfile.TemporaryDirectory() as folder:
            app.config["UPLOAD_FOLDER"] = folder
            self.client.post("/admin/products/new", data={
                "name": "Ваза", "category": "Для дома", "price": "100",
                "art": "mug", "color": "Белый", "active": "active", "description": "Керамика",
                "image_file": (io.BytesIO(b"cover"), "обложка.jpg"),
                "gallery_files": [(io.BytesIO(b"one"), "one.png"), (io.BytesIO(b"two"), "two.webp")]
            }, content_type="multipart/form-data")
            product = db.session.scalar(db.select(Product).where(Product.name == "Ваза"))
            self.assertEqual(product.description, "Керамика")
            self.assertEqual(len(product_gallery(product)), 3)
            old_cover = product.image
            photo = product.photos[0]
            new_cover = photo.image
            self.client.post(f"/admin/products/{product.id}/edit", data={
                "name": product.name, "category": product.category, "price": "100",
                "art": "mug", "color": "Белый", "active": "active", "description": "Керамика",
                "cover_choice": str(photo.id)
            })
            db.session.refresh(product)
            self.assertEqual(product.image, new_cover)
            self.assertIn(old_cover, product_gallery(product))
            self.assertEqual(len(product_gallery(product)), 3)
            page = self.client.get("/").get_data(as_text=True)
            self.assertIn(json.dumps("Керамика")[1:-1], page)
            self.assertIn('id="product-dialog"', page)
            self.assertIn(new_cover, page)

    def test_invalid_admin_input(self):
        self.login()
        self.client.post("/admin/products/new", data={"name": "X", "category": "Y", "price": "-1",
                                                       "art": "mug", "color": "sage"})
        self.assertEqual(len(db.session.scalars(db.select(Product)).all()), 4)
        self.client.post("/admin/slides/new", data={"title": "X", "link": "javascript:alert(1)"})
        self.assertEqual(len(db.session.scalars(db.select(Slide)).all()), 1)

if __name__ == "__main__":
    unittest.main()
