import json


class Cart:
    def __init__(self, items=None):
        self.items = [] if items is None else items

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] = qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for i, item in enumerate(self.items):
            if item["sku"] == sku:
                del self.items[i]
                break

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
        except Exception:
            return cls()


def merge(a, b):
    merged = a
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# Unit tests
import unittest
import os
import tempfile


class TestCart(unittest.TestCase):
    def setUp(self):
        self.cart = Cart()

    def test_mutable_default_argument(self):
        c1 = Cart()
        c1.add("a", 10)
        c2 = Cart()
        c2.add("b", 20)
        self.assertEqual(c1.items, [{"sku": "a", "price": 10, "qty": 1}])
        self.assertEqual(c2.items, [{"sku": "b", "price": 20, "qty": 1}])

    def test_add_existing_updates_qty(self):
        self.cart.add("a", 10, qty=1)
        self.cart.add("a", 10, qty=5)
        self.assertEqual(self.cart.items[0]["qty"], 5)

    def test_remove_without_mutation_during_iteration(self):
        self.cart.add("a", 10)
        self.cart.add("b", 20)
        self.cart.remove("a")
        self.assertEqual(self.cart.items, [{"sku": "b", "price": 20, "qty": 1}])

    def test_remove_empty_cart(self):
        self.cart.remove("nonexistent")
        self.assertEqual(self.cart.items, [])

    def test_total_discount(self):
        self.cart.add("a", 100)
        self.assertEqual(self.cart.total(discount_percent=10), 180)  # 100 * 0.9 * 1.2

    def test_total_tax(self):
        self.cart.add("a", 100)
        self.assertEqual(self.cart.total(tax_rate=0.2), 120)  # 100 * 1.2
        self.assertEqual(self.cart.total(), 120)

    def test_cheapest(self):
        self.cart.add("a", 10)
        self.cart.add("b", 20)
        self.cart.add("c", 15)
        self.assertEqual(self.cart.cheapest(2), [
            {"sku": "b", "price": 20, "qty": 1},
            {"sku": "c", "price": 15, "qty": 1},
        ])

    def test_save_and_load(self):
        path = tempfile.mktemp()
        try:
            self.cart.add("a", 10)
            self.cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, self.cart.items)
        finally:
            if os.path.exists(path):
                os.remove(path)

    def test_load_missing_file(self):
        path = tempfile.mktemp()
        try:
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, [])
        finally:
            if os.path.exists(path):
                os.remove(path)


class TestMerge(unittest.TestCase):
    def test_merge(self):
        a = Cart()
        a.add("a", 10)
        b = Cart()
        b.add("b", 20)
        merged = merge(a, b)
        self.assertEqual(merged.items, [
            {"sku": "a", "price": 10, "qty": 1},
            {"sku": "b", "price": 20, "qty": 1},
        ])


if __name__ == "__main__":
    unittest.main()
