import copy
import json
import os
import tempfile
import unittest
from unittest.mock import patch


class Cart:
    def __init__(self, items=None):
        if items is None:
            self.items = []
        else:
            self.items = copy.deepcopy(items)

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
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTest(unittest.TestCase):
    def test_default_items_are_not_shared(self):
        a = Cart()
        b = Cart()
        a.add("A", 10)
        self.assertEqual(b.items, [])
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])

    def test_init_copies_passed_items(self):
        items = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(items)
        items.append({"sku": "B", "price": 20, "qty": 1})
        items[0]["qty"] = 99
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])
        cart.add("C", 30)
        self.assertEqual(len(items), 2)

    def test_add_accumulates_quantity_for_existing_sku(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        cart.add("A", 10, qty=3)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 5}])

    def test_remove_removes_all_matching_without_skipping(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 20, "qty": 1},
            {"sku": "A", "price": 10, "qty": 3},
        ])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_remove_first_item_keeps_others(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.add("C", 30)
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B", "C"])

    def test_remove_missing_sku_leaves_cart_unchanged(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 1}])
        cart.remove("ZZZ")
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])

    def test_total_accounts_for_quantity(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 2}])
        self.assertEqual(cart.total(tax_rate=0), 20)

    def test_total_applies_discount_as_percentage(self):
        cart = Cart([{"sku": "A", "price": 100, "qty": 1}])
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90)

    def test_total_applies_tax_on_top(self):
        cart = Cart([{"sku": "A", "price": 100, "qty": 1}])
        self.assertEqual(cart.total(tax_rate=0.2), 120)

    def test_total_combined_qty_discount_and_tax(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 3}])
        # subtotal 30, discounted 27, with 10% tax -> 29.7
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.1), 29.7)

    def test_cheapest_returns_n_lowest_in_ascending_order(self):
        cart = Cart([
            {"sku": "A", "price": 30, "qty": 1},
            {"sku": "B", "price": 10, "qty": 1},
            {"sku": "C", "price": 20, "qty": 1},
            {"sku": "D", "price": 40, "qty": 1},
        ])
        result = cart.cheapest(2)
        self.assertEqual(len(result), 2)
        self.assertEqual([i["price"] for i in result], [10, 20])

    def test_cheapest_one(self):
        cart = Cart([
            {"sku": "A", "price": 30, "qty": 1},
            {"sku": "B", "price": 10, "qty": 1},
        ])
        result = cart.cheapest(1)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["sku"], "B")

    def test_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart = Cart()
            cart.add("A", 10, qty=2)
            cart.add("B", 20)
            cart.save(path)
            loaded = Cart.load(path)
            self.assertEqual(loaded.items, cart.items)

    def test_save_closes_file(self):
        written = {}

        class FakeFile:
            def __init__(self):
                self.closed = False

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                self.closed = True
                return False

            def write(self, data):
                written["data"] = data

        fake = FakeFile()
        with patch("builtins.open", return_value=fake):
            Cart([{"sku": "A", "price": 10, "qty": 1}]).save("dummy.json")
        self.assertTrue(fake.closed)
        self.assertIn('"A"', written["data"])

    def test_load_closes_file(self):
        class FakeFile:
            def __init__(self):
                self.closed = False

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                self.closed = True
                return False

            def read(self):
                return '[{"sku": "A", "price": 10, "qty": 1}]'

        fake = FakeFile()
        with patch("builtins.open", return_value=fake):
            cart = Cart.load("dummy.json")
        self.assertTrue(fake.closed)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            cart = Cart.load(os.path.join(tmp, "missing.json"))
            self.assertEqual(cart.items, [])

    def test_load_corrupt_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("not json")
            cart = Cart.load(path)
            self.assertEqual(cart.items, [])

    def test_load_does_not_swallow_unexpected_errors(self):
        class FakeFile:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        with patch("builtins.open", return_value=FakeFile()), \
                patch("json.load", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                Cart.load("dummy.json")

    def test_merge_returns_new_cart_and_does_not_mutate_inputs(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 1}])
        b = Cart([
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 20, "qty": 1},
        ])
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertEqual(a.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertEqual(b.items, [
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 20, "qty": 1},
        ])
        self.assertEqual(merged.items, [
            {"sku": "A", "price": 10, "qty": 3},
            {"sku": "B", "price": 20, "qty": 1},
        ])
        merged.add("A", 10, qty=10)
        self.assertEqual(a.items[0]["qty"], 1)
        self.assertEqual(b.items[0]["qty"], 2)


if __name__ == "__main__":
    unittest.main()
