import json
import unittest
import tempfile
import os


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
            return cls(json.load(open(path)))
        except Exception:
            return cls()


def merge(a, b):
    merged = a
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_mutable_default_argument(self):
        c1 = Cart()
        c1.add("a", 1)
        c2 = Cart()
        self.assertEqual(c2.items, [])

    def test_remove_does_not_skip_items(self):
        c = Cart()
        c.add("a", 1)
        c.add("b", 2)
        c.add("c", 3)
        c.remove("b")
        self.assertEqual([item["sku"] for item in c.items], ["a", "c"])

    def test_total_discount_calculation(self):
        c = Cart()
        c.add("a", 100)
        self.assertEqual(c.total(discount_percent=10, tax_rate=1), 90.0)

    def test_cheapest_returns_n_cheapest_items(self):
        c = Cart()
        c.add("a", 3)
        c.add("b", 1)
        c.add("c", 2)
        self.assertEqual([item["sku"] for item in c.cheapest(2)], ["b", "c"])

    def test_cheapest_returns_n_items_not_n_minus_1(self):
        c = Cart()
        c.add("a", 3)
        c.add("b", 1)
        c.add("c", 2)
        self.assertEqual(len(c.cheapest(2)), 2)

    def test_cheapest_ascending_order(self):
        c = Cart()
        c.add("a", 3)
        c.add("b", 1)
        c.add("c", 2)
        self.assertEqual([item["sku"] for item in c.cheapest(3)], ["b", "c", "a"])

    def test_save_and_load(self):
        c = Cart()
        c.add("a", 10)
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            path = tmp.name
        try:
            c.save(path)
            c2 = Cart.load(path)
            self.assertEqual(c2.items, c.items)
        finally:
            os.unlink(path)

    def test_load_missing_file_returns_empty_cart(self):
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            path = tmp.name
        os.unlink(path)
        self.assertEqual(Cart.load(path).items, [])


if __name__ == "__main__":
    unittest.main()
