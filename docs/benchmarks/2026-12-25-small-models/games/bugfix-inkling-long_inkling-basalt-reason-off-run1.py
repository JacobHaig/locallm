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
            with open(path, "r") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError):
            return cls()
        if not isinstance(data, list):
            return cls()
        return cls(data)


def merge(a, b):
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def test_default_items_are_not_shared(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("a", 1, 1)
        self.assertEqual(c2.items, [])

    def test_init_copies_input_items(self):
        original = [{"sku": "a", "price": 1, "qty": 1}]
        cart = Cart(original)
        cart.add("b", 2, 1)
        self.assertEqual(original, [{"sku": "a", "price": 1, "qty": 1}])
        self.assertIsNot(cart.items, original)

    def test_add_accumulates_quantity(self):
        cart = Cart()
        cart.add("a", 2, 1)
        cart.add("a", 2, 3)
        self.assertEqual(cart.items, [{"sku": "a", "price": 2, "qty": 4}])

    def test_remove_removes_all_matching_items(self):
        cart = Cart([
            {"sku": "a", "price": 1, "qty": 1},
            {"sku": "a", "price": 1, "qty": 1},
            {"sku": "b", "price": 2, "qty": 1},
        ])
        cart.remove("a")
        self.assertEqual([item["sku"] for item in cart.items], ["b"])

    def test_total_uses_quantity_discount_and_tax(self):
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

    def test_save_closes_file_and_roundtrips(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            cart = Cart([{"sku": "a", "price": 2, "qty": 3}])
            with mock.patch("builtins.open", mock.mock_open()) as m:
                cart.save(path)
            m.assert_called_once_with(path, "w")
            m.return_value.__exit__.assert_called_once()
            cart.save(path)
            self.assertEqual(Cart.load(path).items, cart.items)

    def test_load_closes_file_and_returns_empty_on_bad_json(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bad.json")
            with open(path, "w") as f:
                f.write("not json")
            with mock.patch("builtins.open", mock.mock_open(read_data="not json")) as m:
                cart = Cart.load(path)
            self.assertEqual(cart.items, [])
            m.assert_called_once_with(path, "r")
            m.return_value.__exit__.assert_called_once()

    def test_load_returns_empty_cart_for_non_list_json(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "obj.json")
            with open(path, "w") as f:
                f.write('{"sku": "a"}')
            self.assertEqual(Cart.load(path).items, [])

    def test_merge_returns_new_cart_and_accumulates_quantities(self):
        a = Cart([{"sku": "a", "price": 2, "qty": 1}])
        b = Cart([
            {"sku": "a", "price": 2, "qty": 3},
            {"sku": "b", "price": 5, "qty": 1},
        ])
        merged = merge(a, b)
        self.assertEqual(merged.items, [
            {"sku": "a", "price": 2, "qty": 4},
            {"sku": "b", "price": 5, "qty": 1},
        ])
        self.assertEqual(a.items, [{"sku": "a", "price": 2, "qty": 1}])
        self.assertEqual(b.items, [
            {"sku": "a", "price": 2, "qty": 3},
            {"sku": "b", "price": 5, "qty": 1},
        ])


if __name__ == "__main__":
    unittest.main()
