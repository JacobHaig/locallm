"""Minimal shopping-cart utilities (bug-fixed) plus regression tests."""

import copy
import json
import os
import tempfile
import unittest
from unittest import mock


class Cart:
    """A cart of {"sku", "price", "qty"} item dicts."""

    REQUIRED_KEYS = ("sku", "price", "qty")

    def __init__(self, items=None):
        # FIX 1: never use a mutable default argument, and never alias the
        # caller's list (or its item dicts) -- copy defensively.
        self.items = copy.deepcopy(items) if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                # FIX 2: accumulate the quantity instead of overwriting it.
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # FIX 3: build a new list instead of mutating the list we iterate.
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        # FIX 4: account for quantities, apply the discount as a percentage of
        # the subtotal, and return the tax-inclusive total.
        subtotal = sum(item["price"] * item["qty"] for item in self.items)
        discounted = subtotal * (1 - discount_percent / 100)
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        # FIX 5: ascending order, and return n items (not n - 1).
        return sorted(self.items, key=lambda item: item["price"])[:n]

    def save(self, path):
        # FIX 6: close the file (flush + release the handle).
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(self.items))

    @classmethod
    def load(cls, path):
        # FIX 7: close the file, catch only the errors that mean "bad data"
        # (never KeyboardInterrupt/SystemExit), and validate the payload.
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return cls()

        if not isinstance(data, list):
            return cls()
        for item in data:
            if not isinstance(item, dict) or not set(cls.REQUIRED_KEYS) <= set(item):
                return cls()
        return cls(data)


def merge(a, b):
    # FIX 8: start from a *copy* of a so neither input cart is mutated.
    merged = Cart(a.items)
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


class CartConstructionTests(unittest.TestCase):
    def test_default_is_not_shared_between_instances(self):
        """Regression for bug 1: mutable default argument."""
        first, second = Cart(), Cart()
        first.add("A", 1.0)
        self.assertEqual(first.items, [{"sku": "A", "price": 1.0, "qty": 1}])
        self.assertEqual(second.items, [])

    def test_caller_list_and_items_are_not_aliased(self):
        """Regression for bug 1: caller data must stay isolated."""
        source = [{"sku": "A", "price": 1.0, "qty": 1}]
        cart = Cart(source)
        cart.add("B", 2.0, 3)
        cart.items[0]["qty"] = 99
        self.assertEqual(source, [{"sku": "A", "price": 1.0, "qty": 1}])
        self.assertEqual(len(source), 1)


class AddRemoveTests(unittest.TestCase):
    def test_add_accumulates_quantity_for_existing_sku(self):
        """Regression for bug 2."""
        cart = Cart()
        cart.add("A", 5.0, 2)
        cart.add("A", 5.0, 3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)

    def test_add_default_qty_and_new_sku(self):
        cart = Cart()
        cart.add("A", 5.0)
        cart.add("B", 7.5)
        self.assertEqual(
            cart.items,
            [
                {"sku": "A", "price": 5.0, "qty": 1},
                {"sku": "B", "price": 7.5, "qty": 1},
            ],
        )

    def test_remove_removes_every_match_without_skipping(self):
        """Regression for bug 3: mutation during iteration skipped entries."""
        cart = Cart(
            [
                {"sku": "A", "price": 1.0, "qty": 1},
                {"sku": "A", "price": 1.0, "qty": 2},
                {"sku": "B", "price": 2.0, "qty": 1},
                {"sku": "C", "price": 3.0, "qty": 1},
            ]
        )
        cart.remove("A")
        self.assertEqual([item["sku"] for item in cart.items], ["B", "C"])

    def test_remove_missing_sku_is_a_no_op(self):
        cart = Cart([{"sku": "A", "price": 1.0, "qty": 1}])
        cart.remove("NOPE")
        self.assertEqual(len(cart.items), 1)


class TotalTests(unittest.TestCase):
    def test_total_multiplies_price_by_quantity(self):
        """Regression for bug 4: quantities were ignored."""
        cart = Cart()
        cart.add("A", 10.0, 2)
        cart.add("B", 5.0, 1)
        self.assertEqual(cart.total(tax_rate=0.0), 25.0)

    def test_total_applies_discount_as_percentage_then_tax(self):
        """Regression for bug 4: discount formula and tax-inclusive total."""
        cart = Cart()
        cart.add("A", 10.0, 2)
        cart.add("B", 5.0, 2)  # subtotal 30.0
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 32.4)

    def test_total_defaults(self):
        cart = Cart()
        cart.add("A", 15.0)
        self.assertEqual(cart.total(), 18.0)

    def test_total_is_rounded_to_two_decimals(self):
        cart = Cart()
        cart.add("A", 1.0, 3)
        self.assertEqual(cart.total(tax_rate=0.07), 3.21)

    def test_total_of_empty_cart(self):
        self.assertEqual(Cart().total(), 0)


class CheapestTests(unittest.TestCase):
    def test_cheapest_returns_n_cheapest_in_ascending_order(self):
        """Regression for bug 5: reverse order and off-by-one slice."""
        cart = Cart()
        cart.add("A", 30.0)
        cart.add("B", 10.0)
        cart.add("C", 20.0)
        self.assertEqual([item["sku"] for item in cart.cheapest(2)], ["B", "C"])

    def test_cheapest_all_items(self):
        cart = Cart()
        cart.add("A", 3.0)
        cart.add("B", 1.0)
        cart.add("C", 2.0)
        self.assertEqual([item["price"] for item in cart.cheapest(3)], [1.0, 2.0, 3.0])

    def test_cheapest_n_larger_than_cart(self):
        cart = Cart()
        cart.add("A", 2.0)
        self.assertEqual([item["price"] for item in cart.cheapest(5)], [2.0])

    def test_cheapest_does_not_mutate_the_cart(self):
        cart = Cart()
        cart.add("A", 3.0)
        cart.add("B", 1.0)
        cart.cheapest(2)
        self.assertEqual([item["sku"] for item in cart.items], ["A", "B"])


class PersistenceTests(unittest.TestCase):
    def test_save_writes_json_and_closes_the_file(self):
        """Regression for bug 6: the file handle was left open."""
        cart = Cart()
        cart.add("A", 1.5, 2)
        handles = []
        real_open = os.open if False else __builtins__["open"] if isinstance(
            __builtins__, dict
        ) else open

        def tracking_open(*args, **kwargs):
            handle = real_open(*args, **kwargs)
            handles.append(handle)
            return handle

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            with mock.patch("builtins.open", side_effect=tracking_open):
                cart.save(path)
            with open(path, encoding="utf-8") as f:
                self.assertEqual(json.load(f), cart.items)

        self.assertTrue(handles)
        self.assertTrue(all(handle.closed for handle in handles))

    def test_save_then_load_round_trip(self):
        cart = Cart()
        cart.add("A", 1.0, 2)
        cart.add("B", 3.0, 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, cart.items)
        self.assertEqual(loaded.total(tax_rate=0.0), 5.0)

    def test_load_missing_file_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmp:
            cart = Cart.load(os.path.join(tmp, "does-not-exist.json"))
        self.assertEqual(cart.items, [])

    def test_load_invalid_json_returns_empty_cart(self):
        """Regression for bug 7: bad data is handled, not propagated."""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write("{not json at all")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_wrong_shape_returns_empty_cart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write('{"sku": "A"}')
            self.assertEqual(Cart.load(path).items, [])
            with open(path, "w", encoding="utf-8") as f:
                f.write('[{"price": 1.0}]')
            self.assertEqual(Cart.load(path).items, [])

    def test_load_does_not_swallow_keyboard_interrupt(self):
        """Regression for bug 7: bare `except:` hid fatal exceptions."""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write("[]")
            with mock.patch("json.load", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    Cart.load(path)


class MergeTests(unittest.TestCase):
    def test_merge_does_not_modify_either_source_cart(self):
        """Regression for bug 8: merge aliased the first cart."""
        a = Cart()
        a.add("A", 1.0, 1)
        b = Cart()
        b.add("B", 2.0, 2)
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertEqual([item["sku"] for item in a.items], ["A"])
        self.assertEqual(a.items[0]["qty"], 1)
        self.assertEqual([item["sku"] for item in b.items], ["B"])
        self.assertEqual(b.items[0]["qty"], 2)
        self.assertEqual(merged.total(tax_rate=0.0), 5.0)

    def test_merge_combines_shared_skus(self):
        a = Cart()
        a.add("A", 1.0, 1)
        b = Cart()
        b.add("A", 1.0, 4)
        merged = merge(a, b)
        self.assertEqual(len(merged.items), 1)
        self.assertEqual(merged.items[0]["qty"], 5)
        self.assertEqual(a.items[0]["qty"], 1)

    def test_merge_with_empty_carts(self):
        a = Cart()
        b = Cart()
        self.assertEqual(merge(a, b).items, [])
        self.assertEqual(a.items, [])


if __name__ == "__main__":
    unittest.main()
