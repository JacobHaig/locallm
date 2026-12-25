import copy
import json
import os
import tempfile
import unittest
from unittest import mock


class Cart:
    def __init__(self, items=None):
        if items is None:
            self.items = []
        else:
            self.items = copy.deepcopy(list(items))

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
        if n <= 0:
            return []
        return sorted(self.items, key=lambda item: item["price"])[:n]

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("Expected a JSON list of cart items")
        for item in data:
            if not isinstance(item, dict):
                raise ValueError("Cart items must be dictionaries")
            if "sku" not in item or "price" not in item or "qty" not in item:
                raise ValueError("Cart items must contain sku, price, and qty")
        return cls(data)


def merge(a, b):
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def test_default_items_are_independent(self):
        first = Cart()
        second = Cart()
        first.add("a", 10, 2)
        self.assertEqual(second.items, [])

    def test_init_copies_provided_items(self):
        items = [{"sku": "a", "price": 10, "qty": 2}]
        cart = Cart(items)
        items.append({"sku": "b", "price": 20, "qty": 1})
        items[0]["qty"] = 99
        self.assertEqual(cart.items, [{"sku": "a", "price": 10, "qty": 2}])

    def test_add_accumulates_existing_quantity(self):
        cart = Cart()
        cart.add("a", 10, 2)
        cart.add("a", 10, 3)
        self.assertEqual(cart.items, [{"sku": "a", "price": 10, "qty": 5}])

    def test_remove_removes_all_matching_items(self):
        cart = Cart([
            {"sku": "a", "price": 10, "qty": 1},
            {"sku": "a", "price": 12, "qty": 1},
            {"sku": "b", "price": 20, "qty": 1},
        ])
        cart.remove("a")
        self.assertEqual([item["sku"] for item in cart.items], ["b"])

    def test_total_uses_quantity_discount_and_tax(self):
        cart = Cart([
            {"sku": "a", "price": 10, "qty": 3},
            {"sku": "b", "price": 5, "qty": 2},
        ])
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 43.2)

    def test_cheapest_returns_lowest_price_items(self):
        cart = Cart([
            {"sku": "a", "price": 30, "qty": 1},
            {"sku": "b", "price": 10, "qty": 1},
            {"sku": "c", "price": 20, "qty": 1},
        ])
        self.assertEqual([item["sku"] for item in cart.cheapest(2)], ["b", "c"])
        self.assertEqual(cart.cheapest(0), [])

    def test_save_load_round_trip(self):
        items = [{"sku": "a", "price": 10, "qty": 3}]
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "cart.json")
            Cart(items).save(path)
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, items)

    def test_save_uses_context_manager_to_close_file(self):
        items = [{"sku": "a", "price": 10, "qty": 2}]
        with mock.patch("builtins.open") as mock_open:
            f = mock.MagicMock()
            mock_open.return_value.__enter__.return_value = f
            Cart(items).save("ignored.json")
            f.write.assert_called_once_with(json.dumps(items))
            mock_open.return_value.__exit__.assert_called_once()

    def test_load_uses_context_manager_to_close_file(self):
        items = [{"sku": "a", "price": 10, "qty": 2}]
        with mock.patch("builtins.open") as mock_open:
            f = mock.MagicMock()
            f.read.return_value = json.dumps(items)
            mock_open.return_value.__enter__.return_value = f
            loaded = Cart.load("ignored.json")
            self.assertEqual(loaded.items, items)
            mock_open.return_value.__exit__.assert_called_once()

    def test_load_missing_file_raises(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(OSError):
                Cart.load(os.path.join(tmpdir, "does-not-exist.json"))

    def test_load_invalid_json_raises(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "bad.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write("{not json")
            with self.assertRaises(json.JSONDecodeError):
                Cart.load(path)

    def test_load_rejects_non_list_json(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "object.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write(json.dumps({"sku": "a"}))
            with self.assertRaises(ValueError):
                Cart.load(path)

    def test_merge_returns_new_cart_and_combines_quantities(self):
        a = Cart([
            {"sku": "a", "price": 10, "qty": 1},
            {"sku": "b", "price": 20, "qty": 2},
        ])
        b = Cart([
            {"sku": "a", "price": 10, "qty": 3},
            {"sku": "c", "price": 30, "qty": 4},
        ])
        original_a_items = copy.deepcopy(a.items)
        original_b_items = copy.deepcopy(b.items)

        merged = merge(a, b)

        self.assertIsNot(merged, a)
        self.assertEqual(merged.items, [
            {"sku": "a", "price": 10, "qty": 4},
            {"sku": "b", "price": 20, "qty": 2},
            {"sku": "c", "price": 30, "qty": 4},
        ])
        self.assertEqual(a.items, original_a_items)
        self.assertEqual(b.items, original_b_items)


if __name__ == "__main__":
    unittest.main()
