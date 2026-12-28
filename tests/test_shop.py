import io
import os
import unittest

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["ADMIN_PASSWORD"] = "test-password"
from app import app, db, Product, Slide, Order, seed_db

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
                                                  "position": "2", "active": "on"})
        slide = db.session.scalar(db.select(Slide).where(Slide.title == "Скидка"))
        self.assertIsNotNone(slide)
        self.assertIn("Скидка", self.client.get("/").get_data(as_text=True))
        self.client.post(f"/admin/slides/{slide.id}/delete")
        self.assertIsNone(db.session.get(Slide, slide.id))

    def test_invalid_admin_input(self):
        self.login()
        self.client.post("/admin/products/new", data={"name": "X", "category": "Y", "price": "-1",
                                                       "art": "mug", "color": "sage"})
        self.assertEqual(len(db.session.scalars(db.select(Product)).all()), 4)
        self.client.post("/admin/slides/new", data={"title": "X", "link": "javascript:alert(1)"})
        self.assertEqual(len(db.session.scalars(db.select(Slide)).all()), 1)

if __name__ == "__main__":
    unittest.main()
