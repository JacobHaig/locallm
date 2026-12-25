import json
import unittest
import os
import tempfile


class Cart:
    def __init__(self, items=None):
        self.items = items if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for i, item in enumerate(self.items):
            if item["sku"] == sku:
                self.items.pop(i)
                return

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path) as f:
                return cls(json.load(f))
        except (FileNotFoundError, json.JSONDecodeError):
            return cls()


def merge(a, b):
    new_cart = Cart()
    for item in a.items:
        new_cart.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        new_cart.add(item["sku"], item["price"], item["qty"])
    return new_cart


class TestCart(unittest.TestCase):
    def test_mutable_default_argument(self):
        cart1 = Cart()
        cart2 = Cart()
        cart1.add("A", 10)
        self.assertEqual(len(cart1.items), 1)
        self.assertEqual(len(cart2.items), 0)

    def test_add_increments_qty(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("A", 10)
        self.assertEqual(cart.items[0]["qty"], 2)

    def test_remove_one_occurrence(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("A", 10)
        cart.add("A", 10)
        cart.remove("A")
        self.assertEqual(len(cart.items), 2)
        self.assertEqual(cart.items[0]["qty"], 1)

    def test_total_discount_and_tax(self):
        cart = Cart()
        cart.add("A", 100)
        cart.add("B", 200)
        # subtotal = 300, discount 10% -> 270, tax 20% -> 324
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 324.00)

    def test_cheapest_returns_correct_items(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 5)
        cart.add("C", 15)
        self.assertEqual(cart.cheapest(1)[0]["sku"], "B")
        self.assertEqual(cart.cheapest(2)[1]["sku"], "A")
        self.assertEqual(len(cart.cheapest(3)), 3)

    def test_save_and_load(self):
        cart = Cart()
        cart.add("A", 10)
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            tmp_path = tmp.name
        try:
            cart.save(tmp_path)
            loaded = Cart.load(tmp_path)
            self.assertEqual(loaded.items, cart.items)
        finally:
            os.unlink(tmp_path)

    def test_load_missing_file_returns_empty(self):
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            tmp_path = tmp.name
        os.unlink(tmp_path)
        self.assertEqual(Cart.load(tmp_path).items, [])

    def test_load_invalid_json_returns_empty(self):
        with tempfile.NamedTemporaryFile(delete=False, mode='w') as tmp:
            tmp.write("not json")
            tmp_path = tmp.name
        try:
            self.assertEqual(Cart.load(tmp_path).items, [])
        finally:
            os.unlink(tmp_path)

    def test_merge_returns_new_cart(self):
        a = Cart()
        a.add("A", 10, 2)
        b = Cart()
        b.add("A", 10, 3)
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 1)
        self.assertEqual(merged.items[0]["sku"], "A")
        self.assertEqual(merged.items[0]["qty"], 5)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(len(b.items), 1)

    def test_merge_keeps_price_from_first(self):
        a = Cart()
        a.add("A", 10)
        b = Cart()
        b.add("A", 20)
        merged = merge(a, b)
        self.assertEqual(merged.items[0]["price"], 10)


if __name__ == "__main__":
    unittest.main()
