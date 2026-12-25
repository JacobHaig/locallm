import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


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
        subtotal = sum(item["price"] * item["qty"] for item in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        return sorted(self.items, key=lambda item: item["price"])[:n]

    def save(self, path):
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        try:
            with open(path, "r") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return cls()
        if not isinstance(data, list):
            return cls()
        return cls(data)


def merge(a, b):
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def test_default_items_are_not_shared(self):
        a = Cart()
        b = Cart()
        a.add("SKU", 10, 1)
        self.assertEqual(a.items, [{"sku": "SKU", "price": 10, "qty": 1}])
        self.assertEqual(b.items, [])

    def test_add_accumulates_quantity_for_existing_sku(self):
        cart = Cart()
        cart.add("SKU", 5, 2)
        cart.add("SKU", 5, 3)
        self.assertEqual(cart.items, [{"sku": "SKU", "price": 5, "qty": 5}])

    def test_remove_removes_all_matching_items_without_mutation_skip(self):
        cart = Cart([
            {"sku": "SKU", "price": 1, "qty": 1},
            {"sku": "SKU", "price": 1, "qty": 1},
            {"sku": "OTHER", "price": 2, "qty": 1},
        ])
        cart.remove("SKU")
        self.assertEqual([item["sku"] for item in cart.items], ["OTHER"])

    def test_total_uses_quantities_discount_and_tax(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 5, "qty": 1},
        ])
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 27.0)

    def test_cheapest_returns_n_lowest_priced_items(self):
        cart = Cart([
            {"sku": "A", "price": 5, "qty": 1},
            {"sku": "B", "price": 1, "qty": 1},
            {"sku": "C", "price": 3, "qty": 1},
            {"sku": "D", "price": 2, "qty": 1},
        ])
        self.assertEqual([item["sku"] for item in cart.cheapest(2)], ["B", "D"])

    def test_save_writes_json_and_closes_file(self):
        handles = []
        real_open = open

        def recording_open(*args, **kwargs):
            handle = real_open(*args, **kwargs)
            handles.append(handle)
            return handle

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cart.json"
            cart = Cart([{"sku": "A", "price": 10, "qty": 2}])
            with patch("builtins.open", side_effect=recording_open):
                cart.save(path)
            self.assertEqual(len(handles), 1)
            self.assertTrue(handles[0].closed)
            self.assertEqual(json.loads(path.read_text()), cart.items)

    def test_load_reads_json_and_closes_file(self):
        handles = []
        real_open = open

        def recording_open(*args, **kwargs):
            handle = real_open(*args, **kwargs)
            handles.append(handle)
            return handle

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cart.json"
            data = [{"sku": "A", "price": 10, "qty": 2}]
            path.write_text(json.dumps(data))
            with patch("builtins.open", side_effect=recording_open):
                loaded = Cart.load(path)
            self.assertEqual(len(handles), 1)
            self.assertTrue(handles[0].closed)
            self.assertEqual(loaded.items, data)

    def test_load_returns_empty_cart_for_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cart.json"
            path.write_text("{not valid json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_returns_empty_cart_for_non_list_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cart.json"
            path.write_text(json.dumps({"sku": "A", "price": 10, "qty": 1}))
            self.assertEqual(Cart.load(path).items, [])

    def test_load_does_not_swallow_unexpected_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cart.json"
            path.write_text("[]")
            with patch("json.load", side_effect=RuntimeError("boom")):
                with self.assertRaises(RuntimeError):
                    Cart.load(path)

    def test_merge_returns_new_cart_without_mutating_inputs(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 1}])
        b = Cart([
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 20, "qty": 1},
        ])
        a_items_before = [dict(item) for item in a.items]
        b_items_before = [dict(item) for item in b.items]

        merged = merge(a, b)

        self.assertIsInstance(merged, Cart)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(a.items, a_items_before)
        self.assertEqual(b.items, b_items_before)
        self.assertEqual(
            merged.items,
            [
                {"sku": "A", "price": 10, "qty": 3},
                {"sku": "B", "price": 20, "qty": 1},
            ],
        )


if __name__ == "__main__":
    unittest.main()
