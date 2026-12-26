import json
import copy
import unittest
import os
import tempfile


class Cart:
    def __init__(self, items=None):
        self.items = copy.deepcopy(items) if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        self.items = [item for item in self.items if item["sku"] != sku]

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
        except (OSError, ValueError):
            return cls()


def merge(a, b):
    merged = Cart(copy.deepcopy(a.items))
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_mutable_default_not_shared(self):
        c1 = Cart()
        c1.add("A", 10)
        c2 = Cart()
        self.assertEqual(c2.items, [])

    def test_add_increments_qty(self):
        c = Cart()
        c.add("A", 10, qty=2)
        c.add("A", 10, qty=3)
        self.assertEqual(len(c.items), 1)
        self.assertEqual(c.items[0]["qty"], 5)

    def test_remove(self):
        c = Cart()
        c.add("A", 10)
        c.add("B", 20)
        c.add("C", 30)
        c.remove("B")
        self.assertEqual([i["sku"] for i in c.items], ["A", "C"])

    def test_total_uses_qty(self):
        c = Cart()
        c.add("A", 10, qty=3)
        self.assertEqual(c.total(discount_percent=0, tax_rate=0), 30.0)

    def test_total_discount(self):
        c = Cart()
        c.add("A", 100, qty=1)
        self.assertEqual(c.total(discount_percent=10, tax_rate=0), 90.0)

    def test_total_tax(self):
        c = Cart()
        c.add("A", 100, qty=1)
        self.assertEqual(c.total(discount_percent=0, tax_rate=0.2), 120.0)

    def test_total_discount_and_tax(self):
        c = Cart()
        c.add("A", 100, qty=2)
        self.assertEqual(c.total(discount_percent=10, tax_rate=0.2), 216.0)

    def test_cheapest(self):
        c = Cart()
        c.add("A", 30)
        c.add("B", 10)
        c.add("C", 20)
        result = c.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["B", "C"])
        self.assertEqual(len(result), 2)

    def test_save_and_load(self):
        c = Cart()
        c.add("A", 10, qty=2)
        with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as tf:
            path = tf.name
        try:
            c.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, c.items)
        finally:
            os.unlink(path)

    def test_load_missing_file_returns_empty(self):
        loaded = Cart.load("/nonexistent/path.json")
        self.assertEqual(loaded.items, [])

    def test_merge_does_not_mutate_original(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("A", 10, qty=2)
        b.add("B", 20, qty=1)
        merged = merge(a, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(
            merged.items,
            [
                {"sku": "A", "price": 10, "qty": 3},
                {"sku": "B", "price": 20, "qty": 1},
            ],
        )


if __name__ == "__main__":
    unittest.main()
