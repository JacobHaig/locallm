import json
import os
import tempfile
import unittest


class Cart:
    def __init__(self, items=None):
        self.items = items if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] = qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for i, item in enumerate(self.items):
            if item["sku"] == sku:
                self.items.pop(i)
                break

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100.0)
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
                data = json.load(f)
            return cls(data)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return cls()


def merge(a, b):
    merged_items = [dict(item) for item in a.items]
    merged = Cart(merged_items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_mutable_default_argument(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("sku1", 10, 1)
        self.assertIsNot(c1.items, c2.items)
        self.assertEqual(c2.items, [])

    def test_remove_does_not_skip(self):
        cart = Cart()
        for sku in ["a", "b", "c"]:
            cart.add(sku, 10)
        cart.remove("b")
        self.assertEqual([i["sku"] for i in cart.items], ["a", "c"])
        cart.remove("a")
        self.assertEqual([i["sku"] for i in cart.items], ["c"])

    def test_total_discount(self):
        cart = Cart()
        cart.add("x", 100, 2)  # subtotal 200
        self.assertEqual(cart.total(discount_percent=10, tax_rate=1.0), 180.0)
        self.assertEqual(cart.total(discount_percent=20, tax_rate=0.0), 160.0)

    def test_cheapest(self):
        cart = Cart()
        cart.add("a", 5)
        cart.add("b", 1)
        cart.add("c", 3)
        self.assertEqual([i["sku"] for i in cart.cheapest(1)], ["b"])
        self.assertEqual([i["sku"] for i in cart.cheapest(2)], ["b", "c"])
        self.assertEqual([i["sku"] for i in cart.cheapest(3)], ["b", "c", "a"])

    def test_save_closes_file(self):
        cart = Cart()
        cart.add("x", 10)
        fd, path = tempfile.mkstemp()
        os.close(fd)
        try:
            cart.save(path)
            with open(path) as f:
                data = json.load(f)
            self.assertEqual(data, [{"sku": "x", "price": 10, "qty": 1}])
        finally:
            os.remove(path)

    def test_load(self):
        cart = Cart()
        cart.add("x", 10)
        fd, path = tempfile.mkstemp()
        os.close(fd)
        try:
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)
            self.assertEqual(Cart.load("/nonexistent/path"), Cart())
            with open(path, "w") as f:
                f.write("not json")
            self.assertEqual(Cart.load(path), Cart())
        finally:
            os.remove(path)

    def test_merge_no_side_effect(self):
        a = Cart()
        a.add("a", 10)
        b = Cart()
        b.add("a", 20, 2)
        merged = merge(a, b)
        self.assertEqual([i["sku"] for i in a.items], ["a"])
        self.assertEqual(a.items[0]["qty"], 1)
        self.assertEqual(merged.items[0]["qty"], 2)
        self.assertEqual(merged.items[0]["price"], 10)


if __name__ == "__main__":
    unittest.main()
