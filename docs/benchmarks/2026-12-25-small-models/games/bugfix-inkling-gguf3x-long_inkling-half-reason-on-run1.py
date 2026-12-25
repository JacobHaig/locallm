import json
import os
import tempfile
import unittest
from copy import deepcopy
from unittest import mock


class Cart:
    def __init__(self, items=None):
        self.items = deepcopy(items) if items is not None else []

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
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, list):
                return cls()
            return cls(data)
        except (OSError, json.JSONDecodeError):
            return cls()


def merge(a, b):
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def test_default_instances_do_not_share_items(self):
        first = Cart()
        second = Cart()
        first.add("A", 1.0, 1)
        self.assertEqual(second.items, [])

    def test_constructor_copies_items(self):
        source = [{"sku": "A", "price": 1.0, "qty": 1}]
        cart = Cart(source)
        source[0]["price"] = 999.0
        cart.add("B", 2.0, 1)
        self.assertEqual(cart.items[0]["price"], 1.0)

    def test_add_existing_sku_increments_quantity(self):
        cart = Cart([{"sku": "A", "price": 10.0, "qty": 2}])
        cart.add("A", 10.0, 3)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10.0, "qty": 5}])

    def test_remove_deletes_all_matching_items_without_skipping(self):
        cart = Cart([
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "B", "price": 2.0, "qty": 1},
            {"sku": "A", "price": 3.0, "qty": 1},
            {"sku": "C", "price": 4.0, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual([item["sku"] for item in cart.items], ["B", "C"])

    def test_total_uses_quantity_discount_and_tax(self):
        cart = Cart([
            {"sku": "A", "price": 10.0, "qty": 2},
            {"sku": "B", "price": 5.0, "qty": 1},
        ])
        self.assertEqual(cart.total(10, 0.2), 27.0)

    def test_cheapest_returns_lowest_priced_items(self):
        cart = Cart([
            {"sku": "A", "price": 5.0, "qty": 1},
            {"sku": "B", "price": 2.0, "qty": 1},
            {"sku": "C", "price": 3.0, "qty": 1},
            {"sku": "D", "price": 4.0, "qty": 1},
        ])
        self.assertEqual([item["sku"] for item in cart.cheapest(2)], ["B", "C"])

    def test_save_closes_file(self):
        with mock.patch("builtins.open") as open_mock:
            Cart([{"sku": "A", "price": 1.0, "qty": 1}]).save("ignored.json")
            open_mock.assert_called_once()
            file_mock = open_mock.return_value
            file_mock.__enter__.return_value.write.assert_called_once()
            file_mock.__exit__.assert_called_once()

    def test_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "cart.json")
            cart = Cart([
                {"sku": "A", "price": 12.5, "qty": 2},
                {"sku": "B", "price": 3.0, "qty": 1},
            ])
            cart.save(path)
            self.assertEqual(Cart.load(path).items, cart.items)

    def test_load_closes_file(self):
        payload = json.dumps([{"sku": "A", "price": 1.0, "qty": 1}])
        with mock.patch("builtins.open") as open_mock:
            handle = open_mock.return_value.__enter__.return_value
            handle.read.return_value = payload
            loaded = Cart.load("ignored.json")
            handle.read.assert_called()
            open_mock.return_value.__exit__.assert_called_once()
            self.assertEqual(loaded.items, [{"sku": "A", "price": 1.0, "qty": 1}])

    def test_load_closes_file_on_invalid_json(self):
        with mock.patch("builtins.open") as open_mock:
            handle = open_mock.return_value.__enter__.return_value
            handle.read.return_value = "not json"
            loaded = Cart.load("ignored.json")
            self.assertEqual(loaded.items, [])
            open_mock.return_value.__exit__.assert_called_once()

    def test_load_missing_or_invalid_json_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = os.path.join(directory, "missing.json")
            self.assertEqual(Cart.load(missing).items, [])

            bad = os.path.join(directory, "bad.json")
            with open(bad, "w", encoding="utf-8") as f:
                f.write("not json")
            self.assertEqual(Cart.load(bad).items, [])

            obj = os.path.join(directory, "obj.json")
            with open(obj, "w", encoding="utf-8") as f:
                f.write('{"sku": "A"}')
            self.assertEqual(Cart.load(obj).items, [])

    def test_load_does_not_swallow_unexpected_errors(self):
        with mock.patch("builtins.open"), mock.patch("json.load", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                Cart.load("ignored.json")

    def test_merge_returns_new_cart_and_does_not_mutate_inputs(self):
        a = Cart([
            {"sku": "A", "price": 10.0, "qty": 2},
            {"sku": "B", "price": 5.0, "qty": 1},
        ])
        b = Cart([
            {"sku": "A", "price": 10.0, "qty": 1},
            {"sku": "C", "price": 2.0, "qty": 3},
        ])
        a_snapshot = deepcopy(a.items)
        b_snapshot = deepcopy(b.items)

        merged = merge(a, b)

        self.assertIsNot(merged, a)
        self.assertEqual(a.items, a_snapshot)
        self.assertEqual(b.items, b_snapshot)
        self.assertEqual(merged.items, [
            {"sku": "A", "price": 10.0, "qty": 3},
            {"sku": "B", "price": 5.0, "qty": 1},
            {"sku": "C", "price": 2.0, "qty": 3},
        ])

        merged.add("A", 10.0, 1)
        self.assertEqual(a.items[0]["qty"], 2)
        self.assertEqual(merged.items[0]["qty"], 4)


if __name__ == "__main__":
    unittest.main()
