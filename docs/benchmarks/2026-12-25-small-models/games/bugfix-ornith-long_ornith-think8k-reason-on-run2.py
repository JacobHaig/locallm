import json
import os
import tempfile
import unittest


class Cart:
    def __init__(self, items=None):
        self.items = list(items) if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for item in self.items:
            if item["sku"] == sku:
                self.items.remove(item)

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] for i in self.items)
        discounted = subtotal - subtotal * discount_percent / 100
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        with open(path) as f:
            try:
                return cls(json.load(f))
            except json.JSONDecodeError:
                return cls()


def merge(a, b):
    merged = a
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTest(unittest.TestCase):
    def test_add_accumulates_quantity(self):
        cart = Cart()
        cart.add("a", 10)
        cart.add("a", 20)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 2)

    def test_add_new_item(self):
        cart = Cart()
        cart.add("a", 10)
        cart.add("b", 20)
        self.assertEqual([i["sku"] for i in cart.items], ["a", "b"])

    def test_default_items_not_shared(self):
        cart1 = Cart()
        cart2 = Cart()
        cart1.add("a", 1)
        self.assertEqual(cart2.items, [])

    def test_passed_items_not_shared(self):
        passed = [{"sku": "a", "price": 1, "qty": 1}]
        cart = Cart(passed)
        cart.add("a", 1, 2)
        self.assertEqual(passed[0]["qty"], 1)

    def test_remove(self):
        cart = Cart()
        cart.add("a", 10)
        cart.add("b", 20)
        cart.remove("a")
        self.assertEqual([i["sku"] for i in cart.items], ["b"])

    def test_total_no_discount_no_tax(self):
        cart = Cart()
        cart.add("a", 10)
        cart.add("b", 20)
        self.assertEqual(cart.total(0, 0), 30.0)

    def test_total_with_tax(self):
        cart = Cart()
        cart.add("a", 10)
        self.assertEqual(cart.total(0, 0.2), 12.0)

    def test_total_with_discount(self):
        cart = Cart()
        cart.add("a", 100)
        self.assertEqual(cart.total(10, 0), 90.0)

    def test_total_discount_and_tax(self):
        cart = Cart()
        cart.add("a", 100)
        self.assertEqual(cart.total(10, 0.2), 108.0)

    def test_cheapest(self):
        cart = Cart()
        cart.add("a", 30)
        cart.add("b", 10)
        cart.add("c", 20)
        result = cart.cheapest(2)
        self.assertEqual([i["price"] for i in result], [10, 20])

    def test_save_and_load_round_trip(self):
        path = os.path.join(tempfile.mkdtemp(), "cart.json")
        cart = Cart()
        cart.add("a", 10)
        cart.add("b", 20)
        cart.save(path)
        loaded = Cart.load(path)
        self.assertEqual([i["sku"] for i in loaded.items], ["a", "b"])

    def test_load_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            Cart.load("does_not_exist.json")

    def test_load_malformed_returns_empty(self):
        path = os.path.join(tempfile.mkdtemp(), "bad.json")
        with open(path, "w") as f:
            f.write("{not valid json")
        self.assertEqual(Cart.load(path).items, [])

    def test_merge(self):
        a = Cart()
        a.add("a", 10)
        b = Cart()
        b.add("b", 20)
        merged = merge(a, b)
        self.assertEqual([i["sku"] for i in merged.items], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
