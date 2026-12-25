import json
import os
import tempfile
import unittest
from unittest import mock


class Cart:
    def __init__(self, items=None):
        self.items = [] if items is None else list(items)

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        for index, item in enumerate(self.items):
            if item["sku"] == sku:
                del self.items[index]
                break

    def total(self, discount_percent=0, tax_rate=0.2):
        subtotal = sum(item["price"] * item["qty"] for item in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        if n <= 0:
            return []
        return sorted(self.items, key=lambda item: item["price"])[:n]

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        with open(path, "r", encoding="utf-8") as f:
            return cls(json.load(f))


def merge(a, b):
    merged = Cart()
    for item in a.items:
        merged.add(item["sku"], item["price"], item["qty"])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def test_mutable_default_items_not_shared(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10, 1)
        self.assertEqual(c2.items, [])

    def test_add_existing_sku_adds_quantity(self):
        cart = Cart()
        cart.add("A", 10, 1)
        cart.add("A", 10, 2)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 3}])

    def test_remove_only_removes_first_matching_sku(self):
        cart = Cart([
            {"sku": "A", "price": 1, "qty": 1},
            {"sku": "B", "price": 2, "qty": 1},
            {"sku": "A", "price": 1, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual([item["sku"] for item in cart.items], ["B", "A"])

    def test_total_includes_quantity(self):
        cart = Cart()
        cart.add("A", 100, 2)
        self.assertEqual(cart.total(tax_rate=0), 200)

    def test_total_applies_discount_as_percentage(self):
        cart = Cart()
        cart.add("A", 100, 1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90)

    def test_total_includes_tax(self):
        cart = Cart()
        cart.add("A", 100, 1)
        self.assertEqual(cart.total(), 120)

    def test_cheapest_returns_n_cheapest_ascending(self):
        cart = Cart([
            {"sku": "A", "price": 3, "qty": 1},
            {"sku": "B", "price": 1, "qty": 1},
            {"sku": "C", "price": 2, "qty": 1},
            {"sku": "D", "price": 4, "qty": 1},
        ])
        self.assertEqual([item["sku"] for item in cart.cheapest(2)], ["B", "C"])
        self.assertEqual(cart.cheapest(1)[0]["sku"], "B")

    def test_cheapest_returns_empty_for_nonpositive_n(self):
        cart = Cart([{"sku": "A", "price": 1, "qty": 1}])
        self.assertEqual(cart.cheapest(0), [])
        self.assertEqual(cart.cheapest(-1), [])

    def test_save_closes_file(self):
        with mock.patch("builtins.open", mock.mock_open()) as m:
            Cart().save("path")
        self.assertTrue(m.return_value.close.called)

    def test_load_closes_file(self):
        with mock.patch("builtins.open", mock.mock_open()) as m:
            m.return_value.read.return_value = json.dumps([])
            cart = Cart.load("path")
        self.assertTrue(m.return_value.close.called)
        self.assertEqual(cart.items, [])

    def test_load_propagates_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "missing.json")
            with self.assertRaises(FileNotFoundError):
                Cart.load(missing)

            bad = os.path.join(tmp, "bad.json")
            with open(bad, "w", encoding="utf-8") as f:
                f.write("not json")
            with self.assertRaises(json.JSONDecodeError):
                Cart.load(bad)

    def test_save_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart = Cart()
            cart.add("A", 10, 1)
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)

    def test_merge_does_not_mutate_input_carts(self):
        a = Cart()
        b = Cart()
        a.add("A", 10, 1)
        b.add("A", 10, 1)
        merged = merge(a, b)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(b.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(merged.items, [{"sku": "A", "price": 10, "qty": 2}])

    def test_merge_combines_distinct_items(self):
        a = Cart()
        b = Cart()
        a.add("A", 10, 1)
        b.add("B", 20, 1)
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 2)


if __name__ == "__main__":
    unittest.main()
