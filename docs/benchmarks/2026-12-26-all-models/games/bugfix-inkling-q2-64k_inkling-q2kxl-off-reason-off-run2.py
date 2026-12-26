import json
import os
import tempfile
import unittest
from unittest.mock import patch


class Cart:
    def __init__(self, items=None):
        self.items = [dict(item) for item in items] if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(item["price"] * item["qty"] for item in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        return sorted(self.items, key=lambda item: item["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            json.dump(self.items, f)

    @classmethod
    def load(cls, path):
        with open(path) as f:
            return cls(json.load(f))


def merge(a, b):
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def test_default_items_are_not_shared(self):
        a = Cart()
        b = Cart()
        a.add("x", 1, 1)
        self.assertEqual(b.items, [])

    def test_init_copies_input_items(self):
        source = [{"sku": "x", "price": 2, "qty": 1}]
        c = Cart(source)
        c.add("x", 2, 1)
        self.assertEqual(source[0]["qty"], 1)
        self.assertEqual(c.items[0]["qty"], 2)

    def test_add_existing_sku_increments_qty(self):
        c = Cart()
        c.add("x", 2, 2)
        c.add("x", 2, 3)
        self.assertEqual(c.items, [{"sku": "x", "price": 2, "qty": 5}])

    def test_remove_does_not_skip_items(self):
        c = Cart([
            {"sku": "a", "price": 1, "qty": 1},
            {"sku": "b", "price": 2, "qty": 1},
            {"sku": "c", "price": 3, "qty": 1},
        ])
        c.remove("a")
        self.assertEqual([item["sku"] for item in c.items], ["b", "c"])

    def test_total_uses_qty_discount_and_tax(self):
        c = Cart([
            {"sku": "a", "price": 10, "qty": 2},
            {"sku": "b", "price": 5, "qty": 1},
        ])
        self.assertEqual(c.total(discount_percent=10, tax_rate=0.2), 27.0)

    def test_cheapest_returns_lowest_n(self):
        c = Cart([
            {"sku": "a", "price": 5, "qty": 1},
            {"sku": "b", "price": 1, "qty": 1},
            {"sku": "c", "price": 3, "qty": 1},
        ])
        self.assertEqual([item["sku"] for item in c.cheapest(2)], ["b", "c"])

    def test_save_closes_file(self):
        class FakeFile:
            def __init__(self):
                self.closed = False
                self.written = ""

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                self.closed = True
                return False

            def write(self, data):
                self.written += data

        fake = FakeFile()
        with patch("builtins.open", return_value=fake):
            Cart([{"sku": "x", "price": 1, "qty": 1}]).save("ignored")
        self.assertTrue(fake.closed)
        self.assertEqual(json.loads(fake.written), [{"sku": "x", "price": 1, "qty": 1}])

    def test_save_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            c = Cart([{"sku": "x", "price": 10, "qty": 2}])
            c.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, c.items)

    def test_load_does_not_swallow_errors(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bad.json")
            with open(path, "w") as f:
                f.write("not json")
            with self.assertRaises(json.JSONDecodeError):
                Cart.load(path)

    def test_merge_returns_new_cart_and_combines_qty(self):
        a = Cart([{"sku": "x", "price": 2, "qty": 1}])
        b = Cart([
            {"sku": "x", "price": 2, "qty": 3},
            {"sku": "y", "price": 4, "qty": 1},
        ])
        a_snapshot = [dict(item) for item in a.items]
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertEqual(a.items, a_snapshot)
        self.assertEqual(merged.items, [
            {"sku": "x", "price": 2, "qty": 4},
            {"sku": "y", "price": 4, "qty": 1},
        ])


if __name__ == "__main__":
    unittest.main()
