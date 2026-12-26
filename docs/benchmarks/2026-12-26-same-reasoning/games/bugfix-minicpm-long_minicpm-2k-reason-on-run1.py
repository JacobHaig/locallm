import json
import unittest
import tempfile
import os


class Cart:
    def __init__(self, items=None):
        if items is None:
            items = []
        self.items = items

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] = qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * tax_rate, 2)

    def cheapest(self, n):
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path) as f:
                data = json.load(f)
            return cls(data)
        except (FileNotFoundError, json.JSONDecodeError, TypeError):
            return cls()


def merge(a, b):
    merged = a
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_shared_mutable_default(self):
        cart1 = Cart()
        cart2 = Cart()
        cart1.add("A", 10)
        self.assertEqual(cart2.items, [], "Cart instances must not share items list")

    def test_remove_all_matching_items(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "B", "price": 20, "qty": 2},
            {"sku": "A", "price": 15, "qty": 3},
        ])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 2}])

    def test_total_discount(self):
        cart = Cart([
            {"sku": "A", "price": 100, "qty": 1},
        ])
        self.assertEqual(cart.total(discount_percent=10), 90.0)
        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 20.0)

    def test_cheapest_returns_correct_items_and_count(self):
        cart = Cart([
            {"sku": "A", "price": 100, "qty": 1},
            {"sku": "B", "price": 20, "qty": 1},
            {"sku": "C", "price": 50, "qty": 1},
        ])
        self.assertEqual(cart.cheapest(2), [
            {"sku": "B", "price": 20, "qty": 1},
            {"sku": "C", "price": 50, "qty": 1},
        ])
        self.assertEqual(cart.cheapest(0), [])

    def test_save_and_load(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
        ])
        fd, path = tempfile.mkstemp()
        os.close(fd)
        try:
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)
        finally:
            os.remove(path)

    def test_load_missing_file_returns_empty_cart(self):
        fd, path = tempfile.mkstemp()
        os.close(fd)
        try:
            self.assertEqual(Cart.load(path).items, [])
        finally:
            os.remove(path)


if __name__ == "__main__":
    unittest.main()
