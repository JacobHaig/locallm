import json
import copy
import unittest
import os
import tempfile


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
    def test_instances_do_not_share_items(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10)
        self.assertEqual(c2.items, [])

    def test_add_existing_increments_qty(self):
        c = Cart()
        c.add("A", 10, qty=2)
        c.add("A", 10, qty=3)
        self.assertEqual(len(c.items), 1)
        self.assertEqual(c.items[0]["qty"], 5)

    def test_remove_removes_all_matching_and_adjacent(self):
        c = Cart([
            {"sku": "A", "price": 1, "qty": 1},
            {"sku": "B", "price": 2, "qty": 1},
            {"sku": "A", "price": 1, "qty": 1},
            {"sku": "C", "price": 3, "qty": 1},
        ])
        c.remove("A")
        self.assertEqual([i["sku"] for i in c.items], ["B", "C"])

    def test_total_uses_qty(self):
        c = Cart()
        c.add("A", 10, qty=3)
        self.assertEqual(c.total(tax_rate=0), 30.0)

    def test_total_discount_is_percentage(self):
        c = Cart()
        c.add("A", 100, qty=1)
        self.assertEqual(c.total(discount_percent=10, tax_rate=0), 90.0)

    def test_total_applies_tax_as_markup(self):
        c = Cart()
        c.add("A", 100, qty=1)
        self.assertEqual(c.total(tax_rate=0.2), 120.0)

    def test_cheapest_returns_n_cheapest_ascending(self):
        c = Cart([
            {"sku": "A", "price": 30, "qty": 1},
            {"sku": "B", "price": 10, "qty": 1},
            {"sku": "C", "price": 20, "qty": 1},
        ])
        result = c.cheapest(2)
        self.assertEqual([i["sku"] for i in result], ["B", "C"])

    def test_save_and_load_roundtrip(self):
        c = Cart()
        c.add("A", 10, qty=2)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            c.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, c.items)

    def test_load_missing_file_returns_empty(self):
        loaded = Cart.load("/nonexistent/path/cart.json")
        self.assertEqual(loaded.items, [])

    def test_merge_does_not_mutate_first_argument(self):
        a = Cart()
        a.add("A", 10, qty=1)
        b = Cart()
        b.add("A", 10, qty=2)
        b.add("B", 5, qty=1)
        merged = merge(a, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(merged.items, [
            {"sku": "A", "price": 10, "qty": 3},
            {"sku": "B", "price": 5, "qty": 1},
        ])


if __name__ == "__main__":
    unittest.main()
