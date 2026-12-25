import copy
import json
import os
import tempfile
import unittest
from unittest import mock


class Cart:
    def __init__(self, items=None):
        self.items = copy.deepcopy(items) if items is not None else []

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
        return sorted(self.items, key=lambda item: item["price"])[:max(0, n)]

    def save(self, path):
        with open(path, "w") as f:
            json.dump(self.items, f)

    @classmethod
    def load(cls, path):
        try:
            with open(path, "r") as f:
                data = json.load(f)
            if not isinstance(data, list):
                return cls()
            return cls(data)
        except (OSError, json.JSONDecodeError):
            return cls()


def merge(a, b):
    merged = Cart(copy.deepcopy(a.items))
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def test_default_items_are_not_shared(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("a", 1)
        self.assertEqual(c2.items, [])

    def test_init_copies_passed_items(self):
        items = [{"sku": "a", "price": 1, "qty": 1}]
        cart = Cart(items)
        items.append({"sku": "b", "price": 2, "qty": 1})
        self.assertEqual(cart.items, [{"sku": "a", "price": 1, "qty": 1}])

    def test_add_existing_sku_accumulates_quantity(self):
        cart = Cart()
        cart.add("a", 2, 1)
        cart.add("a", 2, 3)
        self.assertEqual(cart.items, [{"sku": "a", "price": 2, "qty": 4}])

    def test_remove_removes_all_matching_items(self):
        cart = Cart([
            {"sku": "a", "price": 1, "qty": 1},
            {"sku": "a", "price": 2, "qty": 1},
            {"sku": "b", "price": 3, "qty": 1},
        ])
        cart.remove("a")
        self.assertEqual([item["sku"] for item in cart.items], ["b"])

    def test_total_uses_price_times_quantity_discount_and_tax(self):
        cart = Cart([
            {"sku": "a", "price": 10, "qty": 2},
            {"sku": "b", "price": 5, "qty": 1},
        ])
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 27.0)

    def test_cheapest_returns_n_lowest_priced_items(self):
        cart = Cart([
            {"sku": "a", "price": 5, "qty": 1},
            {"sku": "b", "price": 1, "qty": 1},
            {"sku": "c", "price": 3, "qty": 1},
        ])
        self.assertEqual([item["sku"] for item in cart.cheapest(2)], ["b", "c"])

    def test_save_writes_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart = Cart([{"sku": "a", "price": 1, "qty": 2}])
            cart.save(path)
            with open(path, "r") as f:
                self.assertEqual(json.load(f), cart.items)

    def test_save_uses_context_manager(self):
        with mock.patch("builtins.open") as mock_open:
            handle = mock_open.return_value
            handle.__enter__.return_value = handle
            Cart([{"sku": "a", "price": 1, "qty": 1}]).save("unused")
            handle.__enter__.assert_called_once()
            handle.__exit__.assert_called_once()

    def test_load_uses_context_manager(self):
        with mock.patch("builtins.open") as mock_open:
            handle = mock_open.return_value
            handle.__enter__.return_value = handle
            handle.read.return_value = "[]"
            Cart.load("unused")
            handle.__enter__.assert_called_once()
            handle.__exit__.assert_called_once()

    def test_load_returns_empty_cart_for_missing_file(self):
        cart = Cart.load("definitely-not-a-real-file.json")
        self.assertEqual(cart.items, [])

    def test_load_does_not_swallow_unexpected_errors(self):
        with mock.patch("json.load", side_effect=ValueError("boom")):
            with self.assertRaises(ValueError):
                Cart.load("unused")

    def test_merge_combines_without_mutating_inputs(self):
        a = Cart([{"sku": "a", "price": 1, "qty": 1}])
        b = Cart([
            {"sku": "a", "price": 1, "qty": 2},
            {"sku": "b", "price": 2, "qty": 1},
        ])
        merged = merge(a, b)
        self.assertEqual(a.items, [{"sku": "a", "price": 1, "qty": 1}])
        self.assertEqual(b.items, [
            {"sku": "a", "price": 1, "qty": 2},
            {"sku": "b", "price": 2, "qty": 1},
        ])
        self.assertEqual(merged.items, [
            {"sku": "a", "price": 1, "qty": 3},
            {"sku": "b", "price": 2, "qty": 1},
        ])


if __name__ == "__main__":
    unittest.main()
