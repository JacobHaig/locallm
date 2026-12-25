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
        for item in self.items:
            if item["sku"] == sku:
                self.items.remove(item)
                break

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        if n <= 0:
            return []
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
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class TestCart(unittest.TestCase):
    def test_mutable_default(self):
        c1 = Cart()
        c1.add("a", 10)
        c2 = Cart()
        self.assertEqual(len(c1.items), 1)
        self.assertEqual(len(c2.items), 0)

    def test_add_increments_qty(self):
        c = Cart()
        c.add("a", 10, 2)
        c.add("a", 10, 3)
        self.assertEqual(c.items[0]["qty"], 5)

    def test_remove_does_not_skip(self):
        c = Cart([{"sku": "a", "price": 1, "qty": 1},
                 {"sku": "b", "price": 2, "qty": 1},
                 {"sku": "c", "price": 3, "qty": 1}])
        c.remove("b")
        self.assertEqual(len(c.items), 2)
        self.assertNotIn("b", [i["sku"] for i in c.items])

    def test_remove_only_first_duplicate(self):
        c = Cart([{"sku": "a", "price": 1, "qty": 1},
                 {"sku": "b", "price": 2, "qty": 1},
                 {"sku": "a", "price": 3, "qty": 1}])
        c.remove("a")
        self.assertEqual(len(c.items), 2)
        self.assertEqual([i["sku"] for i in c.items], ["b", "a"])

    def test_total_includes_qty(self):
        c = Cart([{"sku": "a", "price": 10, "qty": 2}])
        self.assertEqual(c.total(tax_rate=0), 20)

    def test_total_discount(self):
        c = Cart([{"sku": "a", "price": 100, "qty": 1}])
        self.assertEqual(c.total(discount_percent=10, tax_rate=0), 90)

    def test_total_tax(self):
        c = Cart([{"sku": "a", "price": 100, "qty": 1}])
        self.assertEqual(c.total(tax_rate=0.2, discount_percent=0), 120)

    def test_cheapest_n(self):
        c = Cart([{"sku": "a", "price": 5},
                 {"sku": "b", "price": 10},
                 {"sku": "c", "price": 1}])
        self.assertEqual(c.cheapest(2)[0]["sku"], "b")
        self.assertEqual(c.cheapest(2)[1]["sku"], "a")
        self.assertEqual(len(c.cheapest(2)), 2)
        self.assertEqual(c.cheapest(0), [])

    def test_save_load(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            c = Cart([{"sku": "a", "price": 10, "qty": 2}])
            c.save(path)
            c2 = Cart.load(path)
            self.assertEqual(c2.items, c.items)

    def test_load_missing_returns_empty(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "missing.json")
            c = Cart.load(path)
            self.assertEqual(c.items, [])

    def test_load_invalid_json_returns_empty(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bad.json")
            with open(path, "w") as f:
                f.write("{ invalid json")
            c = Cart.load(path)
            self.assertEqual(c.items, [])

    def test_merge_non_mutating(self):
        a = Cart([{"sku": "a", "price": 10, "qty": 2}])
        b = Cart([{"sku": "a", "price": 10, "qty": 3}])
        merged = merge(a, b)
        self.assertEqual(merged.items[0]["qty"], 5)
        self.assertEqual(len(a.items), 1)
        self.assertEqual(a.items[0]["qty"], 2)

    def test_merge_combines_items(self):
        a = Cart([{"sku": "a", "price": 10, "qty": 2}, {"sku": "b", "price": 20, "qty": 1}])
        b = Cart([{"sku": "b", "price": 20, "qty": 4}, {"sku": "c", "price": 30, "qty": 1}])
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 3)
        qty_map = {i["sku"]: i["qty"] for i in merged.items}
        self.assertEqual(qty_map["a"], 2)
        self.assertEqual(qty_map["b"], 5)
        self.assertEqual(qty_map["c"], 1)


if __name__ == "__main__":
    unittest.main()
