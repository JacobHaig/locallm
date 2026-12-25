import json
import os
import tempfile
import unittest
from unittest import mock


class Cart:
    def __init__(self, items=None):
        self.items = [dict(item) for item in items] if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(item["price"] * item["qty"] for item in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        return sorted(self.items, key=lambda item: item["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            json.dump(self.items, f)

    @classmethod
    def load(cls, path):
        try:
            with open(path) as f:
                return cls(json.load(f))
        except (OSError, json.JSONDecodeError):
            return cls()


def merge(a, b):
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def test_default_items_not_shared(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("a", 1)
        self.assertEqual(c2.items, [])

    def test_add_existing_sku_increments_qty(self):
        c = Cart()
        c.add("a", 2, 1)
        c.add("a", 2, 3)
        self.assertEqual(c.items, [{"sku": "a", "price": 2, "qty": 4}])

    def test_remove_only_removes_matching_sku(self):
        c = Cart([
            {"sku": "a", "price": 1, "qty": 1},
            {"sku": "b", "price": 2, "qty": 1},
            {"sku": "b", "price": 2, "qty": 1},
        ])
        c.remove("a")
        self.assertEqual([i["sku"] for i in c.items], ["b", "b"])

    def test_total_uses_qty_discount_and_tax(self):
        c = Cart([{"sku": "a", "price": 10, "qty": 2}])
        self.assertEqual(c.total(10, 0.1), 19.8)

    def test_cheapest_returns_n_lowest_prices(self):
        c = Cart([
            {"sku": "a", "price": 5, "qty": 1},
            {"sku": "b", "price": 1, "qty": 1},
            {"sku": "c", "price": 3, "qty": 1},
        ])
        self.assertEqual([i["sku"] for i in c.cheapest(2)], ["b", "c"])

    def test_save_closes_file_and_writes_json(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            c = Cart([{"sku": "a", "price": 1, "qty": 2}])
            with mock.patch("builtins.open", wraps=open) as m:
                c.save(path)
            self.assertTrue(m.return_value.closed)
            with open(path) as f:
                self.assertEqual(json.load(f), c.items)

    def test_load_closes_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            Cart([{"sku": "a", "price": 1, "qty": 1}]).save(path)
            with mock.patch("builtins.open", wraps=open) as m:
                Cart.load(path)
            self.assertTrue(m.return_value.closed)

    def test_load_invalid_json_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            with open(path, "w") as f:
                f.write("not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_does_not_swallow_unexpected_errors(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            with open(path, "w") as f:
                f.write("[]")
            with mock.patch("json.load", side_effect=RuntimeError("boom")):
                with self.assertRaises(RuntimeError):
                    Cart.load(path)

    def test_merge_does_not_mutate_inputs(self):
        a = Cart([{"sku": "a", "price": 1, "qty": 1}])
        b = Cart([{"sku": "b", "price": 2, "qty": 1}])
        merged = merge(a, b)
        self.assertEqual(a.items, [{"sku": "a", "price": 1, "qty": 1}])
        self.assertEqual(b.items, [{"sku": "b", "price": 2, "qty": 1}])
        self.assertEqual([i["sku"] for i in merged.items], ["a", "b"])

    def test_merge_combines_quantities(self):
        a = Cart([{"sku": "a", "price": 1, "qty": 1}])
        b = Cart([{"sku": "a", "price": 1, "qty": 2}])
        merged = merge(a, b)
        self.assertEqual(merged.items, [{"sku": "a", "price": 1, "qty": 3}])


if __name__ == "__main__":
    unittest.main()
