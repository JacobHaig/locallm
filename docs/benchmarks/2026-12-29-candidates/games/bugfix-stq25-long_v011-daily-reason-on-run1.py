"""Shopping-cart module (bug-fixed) plus regression tests for every bug."""

import builtins
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock


class Cart:
    """A shopping cart of line items shaped like {"sku", "price", "qty"}."""

    def __init__(self, items=None):
        # Bug 1 fix: no shared mutable default; copy caller data so instances
        # never alias each other's (or the caller's) list/dicts.
        self.items = [dict(item) for item in items] if items else []

    def add(self, sku, price, qty=1):
        for item in self.items:
            if item["sku"] == sku:
                # Bug 2 fix: accumulate quantity instead of overwriting it.
                item["qty"] += qty
                return
        self.items.append({"sku": sku, "price": price, "qty": qty})

    def remove(self, sku):
        # Bug 3 fix: build a new list instead of mutating while iterating.
        self.items = [item for item in self.items if item["sku"] != sku]

    def total(self, discount_percent=0, tax_rate=0.2):
        # Bug 4 fix: account for quantity in the subtotal.
        subtotal = sum(i["price"] * i.get("qty", 1) for i in self.items)
        # Bug 5 fix: percentage discount, not an absolute subtraction.
        discounted = subtotal * (1 - discount_percent / 100)
        # Bug 6 fix: add tax on top of the discounted subtotal.
        return round(discounted * (1 + tax_rate), 2)

    def cheapest(self, n):
        # Bug 7 fix: ascending order and no off-by-one in the slice.
        if n <= 0:
            return []
        return sorted(self.items, key=lambda i: i["price"])[:n]

    def save(self, path):
        # Bug 8 fix: context manager guarantees close + flush.
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.items, f)

    @classmethod
    def load(cls, path):
        # Bug 9 fix: close the file, and only swallow expected I/O/parse errors
        # (never KeyboardInterrupt / SystemExit / real bugs).
        try:
            with open(path, "r", encoding="utf-8") as f:
                items = json.load(f)
        except (OSError, ValueError):
            return cls()
        return cls(items)


def merge(a, b):
    # Bug 10 fix: work on a copy so `a` (and `b`) are left untouched.
    merged = Cart(a.items)
    # Bug 11 fix: tolerate items without an explicit quantity.
    for item in b.items:
        merged.add(item["sku"], item["price"], item.get("qty", 1))
    return merged


# --------------------------------------------------------------------------
# Tests: each one fails against the original buggy implementation.
# --------------------------------------------------------------------------


def make_cart(*lines):
    return Cart([{"sku": sku, "price": price, "qty": qty}
                 for sku, price, qty in lines])


class TestInit(unittest.TestCase):
    def test_default_items_are_not_shared_between_instances(self):
        a, b = Cart(), Cart()
        a.add("SKU-1", 10.0)
        self.assertEqual(b.items, [])
        self.assertIsNot(a.items, b.items)

    def test_explicit_items_are_copied_not_aliased(self):
        data = [{"sku": "SKU-1", "price": 5.0, "qty": 1}]
        cart = Cart(data)
        cart.add("SKU-1", 5.0)
        cart.add("SKU-2", 1.0)
        self.assertEqual(data, [{"sku": "SKU-1", "price": 5.0, "qty": 1}])


class TestAdd(unittest.TestCase):
    def test_add_new_item(self):
        cart = Cart()
        cart.add("A", 10.0, 2)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10.0, "qty": 2}])

    def test_add_same_sku_increments_quantity(self):
        cart = Cart()
        cart.add("A", 10.0, 2)
        cart.add("A", 10.0, 3)
        self.assertEqual(cart.items, [{"sku": "A", "price": 10.0, "qty": 5}])

    def test_add_same_sku_default_qty_is_one(self):
        cart = Cart()
        cart.add("A", 10.0)
        cart.add("A", 10.0)
        self.assertEqual(cart.items[0]["qty"], 2)


class TestRemove(unittest.TestCase):
    def test_removes_matching_item(self):
        cart = make_cart(("A", 1.0, 1), ("B", 2.0, 1), ("C", 3.0, 1))
        cart.remove("B")
        self.assertEqual([i["sku"] for i in cart.items], ["A", "C"])

    def test_removes_all_duplicates_without_skipping(self):
        cart = Cart([
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "B", "price": 2.0, "qty": 1},
            {"sku": "A", "price": 1.0, "qty": 1},
        ])
        cart.remove("A")
        self.assertEqual([i["sku"] for i in cart.items], ["B"])

    def test_removing_first_item_does_not_skip_the_next(self):
        cart = Cart([
            {"sku": "A", "price": 1.0, "qty": 1},
            {"sku": "B", "price": 2.0, "qty": 1},
        ])
        cart.remove("A")
        cart.remove("B")
        self.assertEqual(cart.items, [])

    def test_remove_unknown_sku_is_a_no_op(self):
        cart = make_cart(("A", 1.0, 1))
        cart.remove("ZZZ")
        self.assertEqual(len(cart.items), 1)


class TestTotal(unittest.TestCase):
    def test_subtotal_accounts_for_quantity(self):
        cart = make_cart(("A", 10.0, 3))
        self.assertEqual(cart.total(0, 0), 30.0)

    def test_discount_is_a_percentage(self):
        cart = make_cart(("A", 100.0, 2))  # subtotal 200
        self.assertEqual(cart.total(25, 0), 150.0)

    def test_tax_is_applied_on_top_of_the_discounted_total(self):
        cart = make_cart(("A", 100.0, 1))
        self.assertAlmostEqual(cart.total(10, 0.2), 99.0)

    def test_default_arguments(self):
        cart = make_cart(("A", 50.0, 1))
        self.assertAlmostEqual(cart.total(), 60.0)

    def test_empty_cart_totals_zero(self):
        self.assertEqual(Cart().total(), 0.0)

    def test_result_is_rounded_to_two_decimals(self):
        cart = make_cart(("A", 0.333, 3))
        self.assertEqual(cart.total(0, 0), 1.0)


class TestCheapest(unittest.TestCase):
    def setUp(self):
        self.cart = make_cart(("A", 30.0, 1), ("B", 10.0, 1), ("C", 20.0, 1))

    def test_returns_n_cheapest_items_ascending(self):
        self.assertEqual([i["sku"] for i in self.cart.cheapest(2)], ["B", "C"])

    def test_can_return_all_items(self):
        self.assertEqual([i["sku"] for i in self.cart.cheapest(3)],
                         ["B", "C", "A"])

    def test_n_larger_than_cart_size_returns_everything(self):
        self.assertEqual(len(self.cart.cheapest(10)), 3)

    def test_n_zero_returns_empty_list(self):
        self.assertEqual(self.cart.cheapest(0), [])

    def test_does_not_reorder_the_cart(self):
        self.cart.cheapest(2)
        self.assertEqual([i["sku"] for i in self.cart.items], ["A", "B", "C"])


class TestSaveLoad(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.path = os.path.join(self.tmpdir, "cart.json")
        self.real_open = builtins.open

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _open_spy(self, opened):
        real_open = self.real_open

        def spy(*args, **kwargs):
            f = real_open(*args, **kwargs)
            opened.append(f)  # keep a reference so the file is not GC-closed
            return f

        return spy

    def test_save_round_trips_through_load(self):
        cart = make_cart(("A", 10.0, 2))
        cart.save(self.path)
        self.assertEqual(Cart.load(self.path).items, cart.items)

    def test_save_closes_the_file(self):
        opened = []
        with mock.patch("builtins.open", side_effect=self._open_spy(opened)):
            make_cart(("A", 1.0, 1)).save(self.path)
        self.assertTrue(opened)
        self.assertTrue(all(f.closed for f in opened))

    def test_save_flushes_the_entire_payload(self):
        items = [{"sku": "SKU-%04d" % i, "price": float(i), "qty": i}
                 for i in range(500)]
        opened = []
        with mock.patch("builtins.open", side_effect=self._open_spy(opened)):
            Cart(items).save(self.path)
        with self.real_open(self.path, encoding="utf-8") as f:
            self.assertEqual(len(json.load(f)), 500)

    def test_load_missing_file_returns_empty_cart(self):
        cart = Cart.load(os.path.join(self.tmpdir, "does-not-exist.json"))
        self.assertIsInstance(cart, Cart)
        self.assertEqual(cart.items, [])

    def test_load_invalid_json_returns_empty_cart(self):
        with self.real_open(self.path, "w", encoding="utf-8") as f:
            f.write("{not json at all")
        self.assertEqual(Cart.load(self.path).items, [])

    def test_load_closes_the_file(self):
        make_cart(("A", 1.0, 1)).save(self.path)
        opened = []
        with mock.patch("builtins.open", side_effect=self._open_spy(opened)):
            Cart.load(self.path)
        self.assertTrue(opened)
        self.assertTrue(all(f.closed for f in opened))

    def test_load_does_not_swallow_keyboard_interrupt(self):
        make_cart(("A", 1.0, 1)).save(self.path)
        with mock.patch("json.load", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                Cart.load(self.path)

    def test_load_does_not_swallow_system_exit(self):
        make_cart(("A", 1.0, 1)).save(self.path)
        with mock.patch("json.load", side_effect=SystemExit):
            with self.assertRaises(SystemExit):
                Cart.load(self.path)


class TestMerge(unittest.TestCase):
    def test_merge_does_not_mutate_either_input(self):
        a = make_cart(("A", 10.0, 1))
        b = make_cart(("B", 5.0, 2))
        merge(a, b)
        self.assertEqual([i["sku"] for i in a.items], ["A"])
        self.assertEqual([i["sku"] for i in b.items], ["B"])

    def test_merge_returns_a_new_cart(self):
        a, b = Cart(), Cart()
        merged = merge(a, b)
        self.assertIsNot(merged, a)
        self.assertIsNot(merged, b)

    def test_merge_unions_items(self):
        merged = merge(make_cart(("A", 10.0, 1)), make_cart(("B", 5.0, 2)))
        self.assertEqual(sorted(i["sku"] for i in merged.items), ["A", "B"])

    def test_merge_sums_quantities_of_shared_skus(self):
        merged = merge(make_cart(("A", 10.0, 1)), make_cart(("A", 10.0, 2)))
        self.assertEqual(merged.items, [{"sku": "A", "price": 10.0, "qty": 3}])
        self.assertAlmostEqual(merged.total(0, 0), 30.0)

    def test_merge_tolerates_items_without_quantity(self):
        merged = merge(Cart(), Cart([{"sku": "A", "price": 10.0}]))
        self.assertEqual(merged.items, [{"sku": "A", "price": 10.0, "qty": 1}])


if __name__ == "__main__":
    unittest.main()
