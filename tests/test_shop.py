import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from app import app

class ShopTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        app.config.update(TESTING=True, DATABASE=str(Path(self.directory.name) / "test.sqlite3"))
        self.client = app.test_client()

    def tearDown(self):
        self.directory.cleanup()

    def test_catalog_and_filter(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Керамическая кружка", response.get_data(as_text=True))
        response = self.client.get("/", query_string={"category": "Освещение"})
        self.assertIn("Настольная лампа", response.get_data(as_text=True))
        self.assertNotIn("Керамическая кружка", response.get_data(as_text=True))

    def test_order_lifecycle(self):
        self.client.post("/cart/add/1")
        self.client.post("/cart/add/1")
        self.client.post("/cart/add/2")
        self.client.post("/cart", data={"1": "3", "2": "1"})
        response = self.client.get("/checkout")
        self.assertIn("6 160 ₽", response.get_data(as_text=True))
        response = self.client.post("/checkout", data={"name": "Тест", "phone": "12345"})
        self.assertIn("Заказ принят", response.get_data(as_text=True))
        with sqlite3.connect(app.config["DATABASE"]) as connection:
            total, items = connection.execute("SELECT total, items FROM orders").fetchone()
        self.assertEqual(total, 6160)
        self.assertEqual(json.loads(items)[0]["quantity"], 3)
        self.assertEqual(self.client.get("/checkout").status_code, 302)

    def test_empty_and_invalid_cart(self):
        self.assertEqual(self.client.get("/checkout").status_code, 302)
        self.client.post("/cart/add/999")
        self.client.post("/cart", data={"1": "abc", "2": "-1"})
        self.assertIn("Корзина пока пуста", self.client.get("/cart").get_data(as_text=True))

if __name__ == "__main__":
    unittest.main()
