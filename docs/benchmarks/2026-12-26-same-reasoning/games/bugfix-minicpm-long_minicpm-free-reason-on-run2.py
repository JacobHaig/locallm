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
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        self.items = [item for item in self.items if item["sku"] != sku]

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
                data = json.load(f)
            if not isinstance(data, list):
                return cls()
            return cls(data)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return cls()


def merge(a, b):
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_default_items_not_shared(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 1, 1)
        self.assertEqual(c2.items, [])

    def test_add_increments_qty(self):
        c = Cart()
        c.add("A", 10, 1)
        c.add("A", 10, 2)
        self.assertEqual(c.items[0]["qty"], 3)

    def test_remove_no_side_effect(self):
        c = Cart()
        c.add("A", 10, 1)
        c.add("B", 20, 1)
        c.remove("A")
        self.assertEqual(len(c.items), 1)
        self.assertEqual(c.items[0]["sku"], "B")

    def test_remove_does_not_modify_while_iterating(self):
        c = Cart()
        c.add("A", 10, 1)
        c.add("A", 10, 1)
        c.add("B", 20, 1)
        c.remove("A")
        self.assertEqual(len(c.items), 1)
        self.assertEqual(c.items[0]["sku"], "B")

    def test_total_discount(self):
        c = Cart()
        c.add("A", 100, 1)
        self.assertEqual(c.total(discount_percent=10, tax_rate=0.2), 108.0)

    def test_total_tax(self):
        c = Cart()
        c.add("A", 100, 1)
        self.assertEqual(c.total(tax_rate=0.2), 120.0)

    def test_cheapest(self):
        c = Cart()
        c.add("A", 100, 1)
        c.add("B", 50, 1)
        c.add("C", 75, 1)
        self.assertEqual(c.cheapest(2), [{"sku": "B", "price": 50, "qty": 1}, {"sku": "C", "price": 75, "qty": 1}])

    def test_save_load(self):
        c = Cart()
        c.add("A", 10, 2)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            c.save(path)
            c2 = Cart.load(path)
            self.assertEqual(c2.items, c.items)

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "missing.json")
            c = Cart.load(path)
            self.assertEqual(c.items, [])

    def test_merge_no_side_effect(self):
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("B", 20, 1)
        c = merge(a, b)
        self.assertEqual(len(c.items), 2)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(len(b.items), 1)

    def test_merge_combines_duplicate_skus(self):
        a = Cart()
        a.add("A", 10, 1)
        b = Cart()
        b.add("A", 10, 2)
        c = merge(a, b)
        self.assertEqual(len(c.items), 1)
        self.assertEqual(c.items[0]["qty"], 3)


if __name__ == "__main__":
    unittest.main()
