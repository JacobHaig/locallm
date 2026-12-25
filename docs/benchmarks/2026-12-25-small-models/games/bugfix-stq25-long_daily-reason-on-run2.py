"""Shopping-cart module (corrected) plus regression tests for each bug."""

import io
import json
import os
import tempfile
import unittest
from unittest import mock


class Cart:
    """A shopping cart holding {"sku", "price", "qty"} item dicts."""

    def __init__(self, items=None):
        # Fix 1/2: no mutable default argument, and copy the caller's data.
        if items is None:
            items = []
        self.items = [dict(item) for item in items]

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                # Fix 3: increment the existing quantity instead of overwriting.
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Fix 4: build a new list instead of mutating while iterating.
        remaining = []
        for item in self.items:
            if item["sku"] == sku:
                continue
            remaining.append(item)
        self.items = remaining

    def total(self, discount_percent=0, tax_rate=0.2):
        # Fix 5: quantity must be part of the subtotal.
        subtotal = sum(i["price"] * i["qty"] for i in self.items)
        # Fix 6: percentage discount, not an absolute subtraction.
        discounted = subtotal * (1 - discount_percent / 100)
        # Fix 7: return the discounted amount plus tax, not just the tax.
        return round(discounted + discounted * tax_rate, 2)

    def cheapest(self, n):
        # Fix 8: ascending order, and return up to n items.
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        # Fix 9: always close the file.
        with open(path, "w") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        # Fix 10: close the file and only catch expected data errors.
        try:
            with open(path) as f:
                return cls(json.load(f))
        except (OSError, ValueError):
            return cls()


def merge(a, b):
    # Fix 11: work on a fresh cart instead of aliasing/mutating `a`.
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartDefaultsTest(unittest.TestCase):
    def test_default_items_are_not_shared_between_instances(self):
        a, b = Cart(), Cart()
        a.add("x", 1.0)
        self.assertEqual(a.items, [{"sku": "x", "price": 1.0, "qty": 1}])
        self.assertEqual(b.items, [])

    def test_items_passed_in_are_copied(self):
        source = [{"sku": "x", "price": 1.0, "qty": 1}]
        cart = Cart(source)
        cart.items[0]["qty"] = 99
        cart.items.append({"sku": "y", "price": 2.0, "qty": 1})
        self.assertEqual(source, [{"sku": "x", "price": 1.0, "qty": 1}])


class AddTest(unittest.TestCase):
    def test_add_appends_new_item(self):
        cart = Cart()
        cart.add("x", 2.5)
        self.assertEqual(cart.items, [{"sku": "x", "price": 2.5, "qty": 1}])

    def test_add_increments_quantity_of_existing_sku(self):
        cart = Cart()
        cart.add("x", 2.0, 1)
        cart.add("x", 99.0, 3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0], {"sku": "x", "price": 2.0, "qty": 4})


class RemoveTest(unittest.TestCase):
    def test_remove_drops_all_matching_items_without_skipping(self):
        cart = Cart([
            {"sku": "a", "price": 1.0, "qty": 1},
            {"sku": "a", "price": 1.0, "qty": 1},
            {"sku": "b", "price": 2.0, "qty": 1},
        ])
        cart.remove("a")
        self.assertEqual([i["sku"] for i in cart.items], ["b"])

    def test_remove_unknown_sku_is_a_no_op(self):
        cart = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        cart.remove("zzz")
        self.assertEqual(cart.items, [{"sku": "a", "price": 1.0, "qty": 1}])


class TotalTest(unittest.TestCase):
    def setUp(self):
        self.cart = Cart()
        self.cart.add("a", 10.0, 2)  # 20.00
        self.cart.add("b", 5.0, 1)   # 5.00  -> subtotal 25.00

    def test_subtotal_accounts_for_quantity(self):
        self.assertEqual(self.cart.total(0, 0), 25.0)

    def test_discount_is_applied_as_a_percentage(self):
        self.assertEqual(self.cart.total(10, 0), 22.5)

    def test_tax_is_added_to_the_discounted_total(self):
        self.assertEqual(self.cart.total(0, 0.2), 30.0)

    def test_discount_and_tax_combined(self):
        self.assertEqual(self.cart.total(10, 0.2), 27.0)

    def test_empty_cart_totals_zero(self):
        self.assertEqual(Cart().total(50, 0.2), 0.0)


class CheapestTest(unittest.TestCase):
    def setUp(self):
        self.cart = Cart([
            {"sku": "a", "price": 3.0, "qty": 1},
            {"sku": "b", "price": 1.0, "qty": 1},
            {"sku": "c", "price": 2.0, "qty": 1},
        ])

    def test_cheapest_returns_the_n_lowest_priced_items(self):
        self.assertEqual([i["sku"] for i in self.cart.cheapest(2)], ["b", "c"])

    def test_cheapest_single_item(self):
        self.assertEqual([i["sku"] for i in self.cart.cheapest(1)], ["b"])

    def test_cheapest_larger_than_cart_returns_everything_sorted(self):
        self.assertEqual([i["sku"] for i in self.cart.cheapest(10)], ["b", "c", "a"])

    def test_cheapest_does_not_reorder_the_cart(self):
        self.cart.cheapest(3)
        self.assertEqual([i["sku"] for i in self.cart.items], ["a", "b", "c"])


class PersistenceTest(unittest.TestCase):
    def test_save_writes_json_and_closes_the_file(self):
        cart = Cart()
        cart.add("a", 1.5, 2)
        handles = []

        class TrackedFile(io.StringIO):
            pass

        def fake_open(*args, **kwargs):
            fh = TrackedFile()
            handles.append(fh)
            return fh

        with mock.patch("builtins.open", fake_open):
            cart.save("ignored")

        self.assertEqual(len(handles), 1)
        self.assertTrue(handles[0].closed)
        self.assertEqual(json.loads(handles[0].getvalue()),
                         [{"sku": "a", "price": 1.5, "qty": 2}])

    def test_save_and_load_round_trip(self):
        cart = Cart()
        cart.add("a", 1.5, 2)
        cart.add("b", 3.0, 1)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, cart.items)

    def test_load_missing_file_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(Cart.load(os.path.join(d, "nope.json")).items, [])

    def test_load_malformed_json_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bad.json")
            with open(path, "w") as f:
                f.write("{not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_closes_the_file(self):
        payload = json.dumps([{"sku": "a", "price": 1.0, "qty": 1}])
        handles = []

        class TrackedFile(io.StringIO):
            pass

        def fake_open(*args, **kwargs):
            fh = TrackedFile(payload)
            handles.append(fh)
            return fh

        with mock.patch("builtins.open", fake_open):
            cart = Cart.load("ignored")

        self.assertEqual(cart.items, [{"sku": "a", "price": 1.0, "qty": 1}])
        self.assertTrue(handles[0].closed)

    def test_load_does_not_swallow_keyboard_interrupt(self):
        with mock.patch("builtins.open", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load("whatever.json")


class MergeTest(unittest.TestCase):
    def test_merge_returns_a_new_cart(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        b = Cart([{"sku": "b", "price": 2.0, "qty": 1}])
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)
        self.assertEqual(sorted(i["sku"] for i in merged.items), ["a", "b"])

    def test_merge_leaves_sources_untouched(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        b = Cart([{"sku": "b", "price": 2.0, "qty": 1}])
        merge(a, b)
        self.assertEqual(a.items, [{"sku": "a", "price": 1.0, "qty": 1}])
        self.assertEqual(b.items, [{"sku": "b", "price": 2.0, "qty": 1}])

    def test_merge_sums_quantities_for_shared_skus(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        b = Cart([{"sku": "a", "price": 1.0, "qty": 3}])
        merged = merge(a, b)
        self.assertEqual(merged.items, [{"sku": "a", "price": 1.0, "qty": 4}])
        self.assertEqual(a.items, [{"sku": "a", "price": 1.0, "qty": 1}])

    def test_merge_does_not_alias_source_item_dicts(self):
        a = Cart([{"sku": "a", "price": 1.0, "qty": 1}])
        merged = merge(a, Cart())
        merged.items[0]["qty"] = 42
        self.assertEqual(a.items[0]["qty"], 1)


if __name__ == "__main__":
    unittest.main()
