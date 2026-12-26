import json


class Cart:
    def __init__(self, items=None):
        # Copy supplied items (including each dict) so instances and
        # callers never share mutable state.
        self.items = [dict(item) for item in items] if items is not None else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Iterate over a copy to avoid mutating the list while iterating.
        for item in list(self.items):
            if item["sku"] == sku:
                self.items.remove(item)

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
            with open(path, "r") as f:
                return cls(json.load(f))
        except (OSError, ValueError, TypeError):
            return cls()


def merge(a, b):
    # Build a new cart with copied items; never mutate a or b.
    merged = Cart([dict(item) for item in a.items])
    for item in b.items:
        merged.add(item["sku"], item["price"], item["qty"])
    return merged


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------
import builtins
import os
import tempfile
import unittest
from unittest import mock


class TestInit(unittest.TestCase):
    def test_default_items_not_shared(self):
        c1 = Cart()
        c2 = Cart()
        c1.add("A", 10)
        self.assertEqual(c2.items, [])
        c3 = Cart()
        self.assertEqual(c3.items, [])

    def test_init_copies_supplied_list_and_dicts(self):
        source = [{"sku": "A", "price": 10, "qty": 1}]
        cart = Cart(source)
        # Mutating the cart must not mutate the caller's list/dicts.
        cart.add("B", 20)
        self.assertEqual(len(source), 1)
        # Mutating the caller's list/dicts must not mutate the cart.
        source.append({"sku": "C", "price": 30, "qty": 1})
        source[0]["qty"] = 99
        self.assertEqual(len(cart.items), 2)
        self.assertEqual(cart.items[0]["qty"], 1)


class TestAdd(unittest.TestCase):
    def test_add_new_sku(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 2}])

    def test_add_existing_increments_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        cart.add("A", 10, qty=3)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 5)
        self.assertEqual(cart.items[0]["price"], 10)

    def test_add_existing_default_qty_increments_by_one(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("A", 10)
        self.assertEqual(len(cart.items), 1)
        self.assertEqual(cart.items[0]["qty"], 2)


class TestRemove(unittest.TestCase):
    def test_remove_single(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.add("C", 30)
        cart.remove("B")
        self.assertEqual([i["sku"] for i in cart.items], ["A", "C"])

    def test_remove_first_does_not_skip_next(self):
        cart = Cart()
        cart.add("A", 10)
        cart.add("B", 20)
        cart.add("C", 30)
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B", "C"])

    def test_remove_all_duplicate_skus(self):
        cart = Cart([
            {"sku": "A", "price": 10, "qty": 1},
            {"sku": "A", "price": 10, "qty": 2},
            {"sku": "B", "price": 20, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual(cart.items, [{"sku": "B", "price": 20, "qty": 1}])

    def test_remove_nonexistent_is_noop(self):
        cart = Cart()
        cart.add("A", 10)
        cart.remove("ZZZ")
        self.assertEqual(cart.items, [{"sku": "A", "price": 10, "qty": 1}])


class TestTotal(unittest.TestCase):
    def test_total_includes_qty(self):
        cart = Cart()
        cart.add("A", 10, qty=3)   # 30
        cart.add("B", 5, qty=2)    # 10
        self.assertEqual(cart.total(tax_rate=0), 40.0)

    def test_total_discount(self):
        cart = Cart()
        cart.add("A", 100, qty=1)
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0), 90.0)
        self.assertEqual(cart.total(discount_percent=25, tax_rate=0), 75.0)

    def test_total_tax_is_added_not_only_tax(self):
        cart = Cart()
        cart.add("A", 100, qty=1)
        self.assertEqual(cart.total(tax_rate=0.2), 120.0)
        self.assertEqual(cart.total(tax_rate=0.1), 110.0)
        self.assertEqual(cart.total(tax_rate=0), 100.0)

    def test_total_combined_qty_discount_tax(self):
        cart = Cart()
        cart.add("A", 20, qty=3)  # 60, -10% = 54, +20% tax = 64.8
        self.assertEqual(cart.total(discount_percent=10, tax_rate=0.2), 64.8)


class TestCheapest(unittest.TestCase):
    def _cart(self):
        cart = Cart()
        cart.add("expensive", 30)
        cart.add("cheap", 10)
        cart.add("middle", 20)
        return cart

    def test_cheapest_returns_cheapest_first(self):
        result = self._cart().cheapest(3)
        self.assertEqual([i["price"] for i in result], [10, 20, 30])

    def test_cheapest_returns_exactly_n(self):
        cart = self._cart()
        self.assertEqual(len(cart.cheapest(1)), 1)
        self.assertEqual(len(cart.cheapest(2)), 2)
        self.assertEqual(len(cart.cheapest(3)), 3)
        self.assertEqual([i["price"] for i in cart.cheapest(2)], [10, 20])
        self.assertEqual([i["price"] for i in cart.cheapest(1)], [10])


class TestSaveLoad(unittest.TestCase):
    def test_save_load_roundtrip(self):
        cart = Cart()
        cart.add("A", 10, qty=2)
        cart.add("B", 20, qty=1)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            cart.save(path)
            loaded = Cart.load(path)
        self.assertEqual(loaded.items, cart.items)

    def test_save_closes_file(self):
        cart = Cart()
        cart.add("A", 10)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            opened = []
            real_open = builtins.open

            def tracking_open(*args, **kwargs):
                f = real_open(*args, **kwargs)
                opened.append(f)
                return f

            with mock.patch("builtins.open", tracking_open):
                cart.save(path)
        self.assertTrue(opened, "save should open a file")
        self.assertTrue(all(f.closed for f in opened),
                        "save should close the file it opened")

    def test_load_closes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            with open(path, "w") as f:
                f.write(json.dumps([{"sku": "A", "price": 10, "qty": 1}]))
            opened = []
            real_open = builtins.open

            def tracking_open(*args, **kwargs):
                f = real_open(*args, **kwargs)
                opened.append(f)
                return f

            with mock.patch("builtins.open", tracking_open):
                loaded = Cart.load(path)
        self.assertEqual(loaded.items, [{"sku": "A", "price": 10, "qty": 1}])
        self.assertTrue(opened, "load should open a file")
        self.assertTrue(all(f.closed for f in opened),
                        "load should close the file it opened")

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(Cart.load(os.path.join(tmp, "nope.json")).items, [])

    def test_load_corrupt_json_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w") as f:
                f.write("{not json")
            self.assertEqual(Cart.load(path).items, [])

    def test_load_does_not_swallow_keyboardinterrupt(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cart.json")
            with open(path, "w") as f:
                f.write("[]")
            with mock.patch("json.load", side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    Cart.load(path)


class TestMerge(unittest.TestCase):
    def _make(self):
        a = Cart()
        a.add("A", 10, qty=1)
        a.add("B", 20, qty=1)
        b = Cart()
        b.add("B", 20, qty=2)
        b.add("C", 30, qty=1)
        return a, b

    def test_merge_combines_carts(self):
        a, b = self._make()
        merged = merge(a, b)
        by_sku = {i["sku"]: i["qty"] for i in merged.items}
        self.assertEqual(by_sku, {"A": 1, "B": 3, "C": 1})

    def test_merge_does_not_mutate_a(self):
        a, b = self._make()
        before = [dict(i) for i in a.items]
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertEqual(a.items, before)

    def test_merge_does_not_mutate_b(self):
        a, b = self._make()
        before = [dict(i) for i in b.items]
        merge(a, b)
        self.assertEqual(b.items, before)

    def test_merge_result_is_independent(self):
        a, b = self._make()
        merged = merge(a, b)
        merged.add("A", 10, qty=10)
        self.assertEqual(a.items[0]["qty"], 1)


if __name__ == "__main__":
    unittest.main()
