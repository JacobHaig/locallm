import copy
import json
import os
import tempfile
import unittest
from unittest import mock


class Cart:
    def __init__(self, items=None):
        self.items = copy.deepcopy(list(items)) if items is not None else []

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
        with open(path, "r") as f:
            return cls(json.load(f))


def merge(a, b):
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartTests(unittest.TestCase):
    def _open_handles(self, call):
        handles = []
        real_open = open

        def tracking_open(*args, **kwargs):
            handle = real_open(*args, **kwargs)
            handles.append(handle)
            return handle

        with mock.patch("builtins.open", side_effect=tracking_open):
            result = call()
        return result, handles

    def test_default_items_are_not_shared_between_instances(self):
        first = Cart()
        second = Cart()

        first.add("A", 1)

        self.assertEqual(second.items, [])

    def test_constructor_does_not_alias_input_list(self):
        source = [{"sku": "A", "price": 1, "qty": 1}]
        cart = Cart(source)

        cart.items.append({"sku": "B", "price": 2, "qty": 1})
        source.append({"sku": "C", "price": 3, "qty": 1})

        self.assertEqual(source, [
            {"sku": "A", "price": 1, "qty": 1},
            {"sku": "C", "price": 3, "qty": 1},
        ])
        self.assertEqual([item["sku"] for item in cart.items], ["A", "B"])

    def test_add_increments_quantity_for_existing_sku(self):
        cart = Cart()

        cart.add("A", 10, 2)
        cart.add("A", 10, 3)

        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 5}])

    def test_remove_removes_all_matching_items_without_skipping(self):
        cart = Cart([
            {"sku": "A", "price": 1, "qty": 1},
            {"sku": "A", "price": 1, "qty": 2},
            {"sku": "B", "price": 2, "qty": 3},
        ])

        cart.remove("A")

        self.assertEqual(cart.items, [{"sku": "B", "price": 2, "qty": 3}])

    def test_total_includes_quantities(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 2}])

        self.assertEqual(cart.total(discount_percent=0, tax_rate=0), 20.0)

    def test_total_applies_discount_percentage(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 1}])

        self.assertEqual(cart.total(discount_percent=50, tax_rate=0.2), 6.0)

    def test_total_applies_tax_to_discounted_amount(self):
        cart = Cart([{"sku": "A", "price": 10, "qty": 1}])

        self.assertEqual(cart.total(discount_percent=0, tax_rate=0.2), 12.0)

    def test_cheapest_returns_n_lowest_priced_items(self):
        cart = Cart([
            {"sku": "A", "price": 5, "qty": 1},
            {"sku": "B", "price": 1, "qty": 1},
            {"sku": "C", "price": 3, "qty": 1},
            {"sku": "D", "price": 2, "qty": 1},
        ])

        self.assertEqual([item["sku"] for item in cart.cheapest(2)], ["B", "D"])

    def test_save_closes_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "cart.json")
            _, handles = self._open_handles(
                lambda: Cart([{"sku": "A", "price": 1, "qty": 1}]).save(path)
            )

            self.assertEqual(len(handles), 1)
            self.assertTrue(handles[0].closed)

    def test_load_closes_file_and_reads_saved_cart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "cart.json")
            cart = Cart([{"sku": "A", "price": 10, "qty": 2}])
            cart.save(path)

            loaded, handles = self._open_handles(lambda: Cart.load(path))

            self.assertEqual(len(handles), 1)
            self.assertTrue(handles[0].closed)
            self.assertEqual(loaded.items, cart.items)

    def test_load_propagates_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = os.path.join(directory, "missing.json")
            with self.assertRaises(FileNotFoundError):
                Cart.load(missing)

            bad = os.path.join(directory, "bad.json")
            with open(bad, "w") as f:
                f.write("{")
            with self.assertRaises(json.JSONDecodeError):
                Cart.load(bad)

    def test_merge_returns_new_cart_and_does_not_mutate_inputs(self):
        a = Cart([{"sku": "A", "price": 10, "qty": 1}])
        b = Cart([
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 5, "qty": 3},
        ])
        a_before = copy.deepcopy(a.items)
        b_before = copy.deepcopy(b.items)

        merged = merge(a, b)

        self.assertIsNot(merged, a)
        self.assertEqual(a.items, a_before)
        self.assertEqual(b.items, b_before)
        self.assertEqual(merged.items, [
            {"sku": "A", "price": 10, "qty": 3},
            {"sku": "B", "price": 5, "qty": 3},
        ])


if __name__ == "__main__":
    unittest.main()
