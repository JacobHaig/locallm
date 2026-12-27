import json
import unittest
import tempfile
import os


class Cart:
    def __init__(self, items=None):
        # Copy items to avoid sharing/mutating the caller's list.
        self.items = [dict(item) for item in items] if items else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for item in list(self.items):
            if item["sku"] == sku:
                self.items.remove(item)
                return

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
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
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_default_items_not_shared(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10)
        self.assertEqual(c2.items, [])

    def test_add_increments_qty(self):
        c = Cart()
        c.add("A", 10, qty=2)
        c.add("A", 10, qty=3)
        self.assertEqual(c.items, [{"sku": "A", "price": 10, "qty": 5}])

    def test_remove(self):
        c = Cart()
        c.add("A", 10)
        c.add("B", 20)
        c.add("C", 30)
        c.remove("B")
        self.assertEqual([i["sku"] for i in c.items], ["A", "C"])
        c.remove("A")
        self.assertEqual([i["sku"] for i in c.items], ["C"])

    def test_total_qty_discount_and_tax(self):
        c = Cart()
        c.add("A", 10, qty=2)  # subtotal 20
        # No discount, 20% tax: 20 * 1.2 = 24.0
        self.assertEqual(c.total(), 24.0)
        # 10% discount, no tax: 20 * 0.9 = 18.0
        self.assertEqual(c.total(discount_percent=10, tax_rate=0), 18.0)
        # 10% discount, 20% tax: 20 * 0.9 * 1.2 = 21.6
        self.assertEqual(c.total(discount_percent=10, tax_rate=0.2), 21.6)

    def test_cheapest_returns_n_cheapest(self):
        c = Cart()
        c.add("A", 30)
        c.add("B", 10)
        c.add("C", 20)
        result = c.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["B", "C"])
        self.assertEqual(len(c.cheapest(3)), 3)

    def test_save_and_load_roundtrip(self):
        c = Cart()
        c.add("A", 10, qty=2)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            c.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, c.items)

    def test_load_missing_file_returns_empty_cart(self):
        self.assertEqual(Cart.load("/nonexistent/path/cart.json").items, [])

    def test_merge_does_not_mutate_original(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("A", 10, qty=2)
        b.add("B", 20, qty=1)
        merged = merge(a, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(merged.items, [
            {"sku": "A", "price": 10, "qty": 3},
            {"sku": "B", "price": 20, "qty": 1},
        ])
        self.assertIsNot(merged, a)


if __name__ == "__main__":
    unittest.main()
